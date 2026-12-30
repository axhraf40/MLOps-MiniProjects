"""Clusters et instances de calcul simulés, file d'attente et exécution des jobs (processus ou Docker)."""
import hashlib
import os
import random
import re
import shlex
import shutil
import string
import subprocess
import sys
import threading
import time
from pathlib import Path

import yaml

from . import config, couts, espaces, processus, store
from .schemas import ErreurPlateforme, ref_asset, valider, verifier_nom

ICI = Path(__file__).resolve().parent
LANCEUR = ICI / 'lanceur.py'
PROCS_JOBS = {}        # (ws, job) -> {'pid': ..., 'conteneur': ...}
ANNULES = set()
_BOUCLE = {'thread': None, 'stop': False}

FINAUX = ('Completed', 'Failed', 'Canceled')
ADJ = ['calme', 'vif', 'doux', 'brave', 'sage', 'agile', 'clair', 'patient', 'rapide', 'serein', 'tenace',
       'joyeux', 'discret', 'habile', 'curieux', 'loyal', 'subtil', 'radieux']
NOMS = ['ocean', 'cedre', 'atlas', 'faucon', 'dune', 'olive', 'argan', 'oasis', 'corail', 'lynx', 'zephyr',
        'comete', 'safran', 'menthe', 'figuier', 'gazelle', 'ksar', 'riad']


def execution_courante():
    return store.meta('execution', 'process')


# ------------------------------------------------------------------ ressources de calcul
def calcul(ws, nom):
    nom = str(nom)
    if nom.startswith('azureml:'):
        nom = nom[len('azureml:'):]
    c = store.un('SELECT * FROM calculs WHERE ws=? AND nom=?', (ws['id'], nom))
    if not c:
        raise ErreurPlateforme("Ressource de calcul « %s » introuvable. Ressources : %s" % (
            nom, ', '.join(x['nom'] for x in calculs(ws)) or 'aucune'), 404)
    return c


def calculs(ws):
    return store.tous("SELECT * FROM calculs WHERE ws=? AND type!='serverless' ORDER BY cree", (ws['id'],))


def noeuds(ws, nom):
    return store.tous('SELECT * FROM noeuds WHERE ws=? AND calcul=? ORDER BY id', (ws['id'], nom))


def vue_calcul(ws, c):
    ns = noeuds(ws, c['nom'])
    v = {'id': espaces._id('resourceGroups', ws['groupe'], 'workspaces', ws['nom'], 'computes', c['nom']),
         'name': c['nom'], 'type': c['type'], 'size': c['taille'], 'location': ws['region'],
         'provisioning_state': c['etat'], 'tier': 'dedicated',
         'prix_simule_usd_par_heure_et_noeud': config.prix(c['taille']),
         'creation_context': {'created_at': espaces.iso(c['cree'])}}
    if c['type'] == 'amlcompute':
        v.update({'min_instances': c['min_inst'], 'max_instances': c['max_inst'],
                  'idle_time_before_scale_down': c['inactivite'],
                  'current_node_count': len(ns),
                  'nodes': {'starting': sum(n['etat'] == 'demarrage' for n in ns),
                            'idle': sum(n['etat'] == 'inactif' for n in ns),
                            'busy': sum(n['etat'] == 'occupe' for n in ns)}})
    else:
        v['state'] = c['etat']
    return v


def creer_calcul(ws, doc, fichier='paramètres'):
    doc = dict(doc)
    valider(doc, 'compute', fichier)
    nom = doc['name']
    verifier_nom(nom, 'compute')
    type_ = str(doc.get('type', 'amlcompute')).lower()
    if type_ not in ('amlcompute', 'computeinstance'):
        raise ErreurPlateforme("Type de calcul « %s » non pris en charge : AmlCompute (cluster) ou ComputeInstance."
                               % doc.get('type'))
    taille = doc.get('size') or 'Standard_DS3_v2'
    if taille not in config.PRIX:
        raise ErreurPlateforme("Taille de machine inconnue « %s ». Tailles disponibles : %s" % (
            taille, ', '.join(config.PRIX)))
    mn = int(doc.get('min_instances', 0))
    mx = int(doc.get('max_instances', 1 if type_ == 'computeinstance' else 4))
    if mn < 0 or mx < 1 or mn > mx:
        raise ErreurPlateforme("Il faut 0 ≤ min_instances ≤ max_instances et max_instances ≥ 1 (reçu %d et %d)."
                               % (mn, mx))
    if mx > 8:
        raise ErreurPlateforme("max_instances limité à 8 sur cette plateforme locale (quota).")
    inact = int(doc.get('idle_time_before_scale_down', 120))
    if store.un('SELECT 1 FROM calculs WHERE ws=? AND nom=?', (ws['id'], nom)):
        raise ErreurPlateforme("La ressource de calcul « %s » existe déjà. Pour la modifier : amlocal ml compute "
                               "update ; pour la supprimer : amlocal ml compute delete -n %s" % (nom, nom), 409)
    etat = 'Running' if type_ == 'computeinstance' else 'Succeeded'
    if type_ == 'computeinstance':
        mn, mx = 1, 1
    store.ex('INSERT INTO calculs (ws, nom, type, taille, min_inst, max_inst, inactivite, cree, etat) '
             'VALUES (?,?,?,?,?,?,?,?,?)', (ws['id'], nom, type_, taille, mn, mx, inact, time.time(), etat))
    return calcul(ws, nom)


def maj_calcul(ws, nom, min_inst=None, max_inst=None, inactivite=None):
    c = calcul(ws, nom)
    if c['type'] != 'amlcompute':
        raise ErreurPlateforme("Seul un cluster (AmlCompute) se met à jour ; une instance se démarre ou s'arrête.")
    mn = c['min_inst'] if min_inst is None else int(min_inst)
    mx = c['max_inst'] if max_inst is None else int(max_inst)
    if mn < 0 or mx < 1 or mn > mx:
        raise ErreurPlateforme("Il faut 0 ≤ min_instances ≤ max_instances.")
    store.maj('calculs', {'ws': ws['id'], 'nom': nom}, min_inst=mn, max_inst=mx,
              inactivite=c['inactivite'] if inactivite is None else int(inactivite))
    return calcul(ws, nom)


def demarrer_arreter(ws, nom, demarrer):
    c = calcul(ws, nom)
    if c['type'] != 'computeinstance':
        raise ErreurPlateforme("start/stop concerne une instance de calcul (ComputeInstance). Un cluster libère "
                               "seul ses nœuds : réglez min_instances à 0.")
    if not demarrer and any(n['etat'] == 'occupe' for n in noeuds(ws, nom)):
        raise ErreurPlateforme("Un job utilise l'instance : attendez sa fin ou annulez-le.", 409)
    store.maj('calculs', {'ws': ws['id'], 'nom': nom}, etat='Running' if demarrer else 'Stopped',
              min_inst=1 if demarrer else 0)
    if not demarrer:
        for n in noeuds(ws, nom):
            _liberer_noeud(n)
    return calcul(ws, nom)


def supprimer_calcul(ws, nom):
    c = calcul(ws, nom)
    if any(n['etat'] == 'occupe' for n in noeuds(ws, nom)):
        raise ErreurPlateforme("Des jobs tournent sur « %s » : annulez-les avant de supprimer." % nom, 409)
    for n in noeuds(ws, nom):
        _liberer_noeud(n)
    store.ex('DELETE FROM calculs WHERE ws=? AND nom=?', (ws['id'], c['nom']))


def supprimer_tout(ws):
    for j in store.tous("SELECT * FROM jobs WHERE ws=? AND statut NOT IN ('Completed','Failed','Canceled')",
                        (ws['id'],)):
        try:
            annuler(ws, j['nom'])
        except ErreurPlateforme:
            pass
    for n in store.tous('SELECT * FROM noeuds WHERE ws=?', (ws['id'],)):
        _liberer_noeud(n)


def _creer_noeud(ws, c, job=None):
    cid = couts.ouvrir(ws['groupe'], ws['nom'], c['nom'],
                       'instance' if c['type'] == 'computeinstance' else 'noeud', c['taille'], config.prix(c['taille']))
    return store.ex('INSERT INTO noeuds (ws, calcul, etat, depuis, job, cout_id) VALUES (?,?,?,?,?,?)',
                    (ws['id'], c['nom'], 'demarrage', time.time(), job, cid))


def _liberer_noeud(n, t=None):
    couts.fermer(n['cout_id'], t)
    store.ex('DELETE FROM noeuds WHERE id=?', (n['id'],))


# ------------------------------------------------------------------ jobs : création
def _nom_job():
    return '%s_%s_%s' % (random.choice(ADJ), random.choice(NOMS),
                         ''.join(random.choice(string.ascii_lowercase + string.digits) for _ in range(8)))


def _evenement(ws, nom, statut, message=''):
    j = store.un('SELECT evenements FROM jobs WHERE ws=? AND nom=?', (ws['id'], nom))
    ev = store.jl(j['evenements'], []) if j else []
    ev.append([time.time(), statut, message])
    store.maj('jobs', {'ws': ws['id'], 'nom': nom}, statut=statut, evenements=store.jd(ev))


def _resoudre_entrees(ws, doc, base):
    res = {}
    for nom, val in (doc.get('inputs') or {}).items():
        if isinstance(val, dict):
            type_ = str(val.get('type', 'uri_folder')).lower()
            if 'path' not in val:
                if 'value' in val or 'default' in val:
                    res[nom] = {'genre': 'valeur', 'valeur': val.get('value', val.get('default'))}
                    continue
                raise ErreurPlateforme("Entrée « %s » : champ path manquant." % nom)
            chemin = str(val['path'])
            if chemin.startswith('azureml:') and not chemin.startswith('azureml://'):
                n, v = ref_asset(chemin)
                d = espaces.donnee(ws, n, v)
                res[nom] = {'genre': 'donnees', 'type': d['type'], 'hote': d['chemin'],
                            'ref': 'azureml:%s:%s' % (d['nom'], d['version'])}
            elif re.match(r'^[a-z]+://', chemin):
                raise ErreurPlateforme("Entrée « %s » : chemin distant %s non pris en charge en local. Enregistrez "
                                       "les données (amlocal ml data create) puis utilisez azureml:NOM:VERSION."
                                       % (nom, chemin))
            else:
                p = (Path(base) / chemin).resolve()
                if not p.exists():
                    raise ErreurPlateforme("Entrée « %s » : chemin local introuvable %s" % (nom, p), 404)
                if type_ == 'uri_file' and not p.is_file():
                    raise ErreurPlateforme("Entrée « %s » : uri_file attend un fichier." % nom)
                res[nom] = {'genre': 'donnees', 'type': type_, 'hote': str(p), 'ref': chemin}
        else:
            res[nom] = {'genre': 'valeur', 'valeur': val}
    return res


def creer_job(ws, doc, base, nom=None, fichier='job.yml'):
    doc = dict(doc)
    valider(doc, 'job', fichier)
    if str(doc.get('type', 'command')).lower() != 'command':
        raise ErreurPlateforme("Seuls les jobs de type command sont pris en charge (type: command).")
    base = Path(base)
    # environnement
    env = doc['environment']
    if isinstance(env, dict):
        e = espaces.creer_environnement(ws, dict(env, name=env.get('name', 'environnement-anonyme')), base, fichier,
                                        version=hashlib.md5(store.jd(env).encode()).hexdigest()[:8])
    else:
        n, v = ref_asset(env)
        e = espaces.environnement(ws, n, v)
    # calcul
    if doc.get('compute'):
        c = calcul(ws, doc['compute'])
        if c['type'] == 'computeinstance' and c['etat'] != 'Running':
            raise ErreurPlateforme("L'instance « %s » est arrêtée : amlocal ml compute start -n %s" % (c['nom'],
                                                                                                       c['nom']), 409)
    else:
        c = store.un("SELECT * FROM calculs WHERE ws=? AND nom='serverless'", (ws['id'],))
        if not c:
            store.ex("INSERT INTO calculs (ws, nom, type, taille, min_inst, max_inst, inactivite, cree, etat) "
                     "VALUES (?, 'serverless', 'serverless', 'Standard_DS3_v2', 0, 4, 0, ?, 'Succeeded')",
                     (ws['id'], time.time()))
            c = calcul(ws, 'serverless')
    # code
    code = None
    if doc.get('code'):
        code = (base / str(doc['code'])).resolve()
        if not code.exists():
            raise ErreurPlateforme("Dossier de code introuvable : %s (relatif à %s)" % (doc['code'], fichier), 404)
    entrees = _resoudre_entrees(ws, doc, base)
    commande = str(doc['command']).strip()
    for m in re.findall(r'\$\{\{\s*([\w.]+)\s*\}\}', commande):
        genre, _, cle = m.partition('.')
        if genre == 'inputs' and cle not in entrees:
            raise ErreurPlateforme("La commande utilise ${{inputs.%s}} mais cette entrée n'est pas déclarée dans "
                                   "inputs." % cle)
        if genre == 'outputs' and cle not in (doc.get('outputs') or {}):
            raise ErreurPlateforme("La commande utilise ${{outputs.%s}} mais cette sortie n'est pas déclarée." % cle)
        if genre not in ('inputs', 'outputs'):
            raise ErreurPlateforme("Expression ${{%s}} non reconnue : ${{inputs.X}} ou ${{outputs.X}}." % m)
    nom = nom or doc.get('name') or _nom_job()
    if store.un('SELECT 1 FROM jobs WHERE ws=? AND nom=?', (ws['id'], nom)):
        raise ErreurPlateforme("Un job nommé %s existe déjà." % nom, 409)
    experience = doc.get('experiment_name') or base.name or 'Default'
    store.ex('INSERT INTO jobs (ws, nom, nom_affiche, experience, statut, calcul, environnement, commande, entrees, '
             'cree, execution, yaml, code, evenements) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
             (ws['id'], nom, doc.get('display_name') or nom, experience, 'NotStarted', c['nom'],
              '%s:%s' % (e['nom'], e['version']), commande,
              store.jd({'entrees': entrees, 'sorties': doc.get('outputs') or {},
                        'variables': doc.get('environment_variables') or {}}),
              time.time(), execution_courante(), yaml.safe_dump(doc, allow_unicode=True, sort_keys=False),
              str(code) if code else None, store.jd([])))
    _evenement(ws, nom, 'Queued', 'job accepté, en attente d\'un nœud de « %s »' % c['nom'])
    return job(ws, nom)


def job(ws, nom):
    j = store.un('SELECT * FROM jobs WHERE ws=? AND nom=?', (ws['id'], nom))
    if not j:
        raise ErreurPlateforme("Job « %s » introuvable." % nom, 404)
    return j


def jobs(ws, limite=None):
    sql = 'SELECT * FROM jobs WHERE ws=? ORDER BY cree DESC'
    if limite:
        sql += ' LIMIT %d' % int(limite)
    return store.tous(sql, (ws['id'],))


def dossier_job(ws, nom):
    return Path(ws['dossier']) / 'jobs' / nom


def vue_job(ws, j):
    e = store.jl(j['entrees'], {})
    entrees = {}
    for k, v in (e.get('entrees') or {}).items():
        entrees[k] = v['valeur'] if v['genre'] == 'valeur' else {'type': v['type'], 'path': v['ref']}
    return {'id': espaces._id('resourceGroups', ws['groupe'], 'workspaces', ws['nom'], 'jobs', j['nom']),
            'name': j['nom'], 'display_name': j['nom_affiche'], 'type': 'command', 'status': j['statut'],
            'experiment_name': j['experience'], 'compute': 'azureml:' + j['calcul'],
            'environment': 'azureml:' + j['environnement'], 'command': j['commande'], 'inputs': entrees,
            'outputs': {'default': {'type': 'uri_folder', 'path': 'azureml://jobs/%s/outputs/artifacts' % j['nom']}},
            'mlflow_run_id': j['run_id'], 'execution': j['execution'],
            'services': {'Studio': {'endpoint': '%s/ws/%s/%s/jobs/%s' % (config.URL, ws['groupe'], ws['nom'],
                                                                         j['nom'])}},
            'creation_context': {'created_at': espaces.iso(j['cree'])},
            'start_time': espaces.iso(j['debut']), 'end_time': espaces.iso(j['fin']),
            'error': j['erreur']}


def annuler(ws, nom):
    j = job(ws, nom)
    if j['statut'] in FINAUX:
        return j
    ANNULES.add((ws['id'], nom))
    p = PROCS_JOBS.get((ws['id'], nom))
    if p:
        if p.get('conteneur'):
            subprocess.run(['docker', 'rm', '-f', p['conteneur']], capture_output=True)
        if p.get('pid'):
            processus.tuer(p['pid'])
    if j['statut'] in ('NotStarted', 'Queued', 'Starting'):
        _evenement(ws, nom, 'Canceled', 'annulé avant le démarrage')
        store.maj('jobs', {'ws': ws['id'], 'nom': nom}, fin=time.time())
        n = store.un('SELECT * FROM noeuds WHERE ws=? AND job=?', (ws['id'], nom))
        if n:
            store.maj('noeuds', {'id': n['id']}, job=None)
    return job(ws, nom)


# ------------------------------------------------------------------ ordonnanceur (nœuds + file d'attente)
def _tour():
    t = time.time()
    for c in store.tous('SELECT * FROM calculs'):
        ws = store.un('SELECT * FROM workspaces WHERE id=?', (c['ws'],))
        if not ws or ws['etat'] != 'Succeeded':
            continue
        ns = noeuds(ws, c['nom'])
        for n in ns:
            if n['etat'] == 'demarrage' and t - n['depuis'] >= config.DELAI_NOEUD:
                store.maj('noeuds', {'id': n['id']}, etat='inactif', depuis=t)
        ns = noeuds(ws, c['nom'])
        file = store.tous("SELECT * FROM jobs WHERE ws=? AND calcul=? AND statut IN ('Queued','Starting') "
                          "ORDER BY cree", (ws['id'], c['nom']))
        libres = [n for n in ns if n['etat'] == 'inactif' and not n['job']]
        en_demarrage = [n for n in ns if n['etat'] == 'demarrage']
        attente = 0
        for j in file:
            if libres:
                n = libres.pop(0)
                store.maj('noeuds', {'id': n['id']}, etat='occupe', job=j['nom'], depuis=t)
                store.maj('jobs', {'ws': ws['id'], 'nom': j['nom']}, noeud=n['id'])
                _evenement(ws, j['nom'], 'Preparing', 'nœud %d attribué ; préparation de l\'environnement' % n['id'])
                threading.Thread(target=_executer, args=(ws['id'], j['nom']), daemon=True).start()
                continue
            attente += 1
            if attente <= len(en_demarrage):
                if j['statut'] != 'Starting':
                    _evenement(ws, j['nom'], 'Starting', 'démarrage d\'un nœud du cluster « %s » en cours' % c['nom'])
            elif len(ns) < c['max_inst']:
                _creer_noeud(ws, c)
                ns = noeuds(ws, c['nom'])
                en_demarrage = [n for n in ns if n['etat'] == 'demarrage']
                _evenement(ws, j['nom'], 'Starting', 'allocation d\'un nouveau nœud %s (≈ %g s ici, plusieurs minutes '
                                                     'dans le cloud)' % (c['taille'], config.DELAI_NOEUD))
            elif not store.jl(j['evenements'], [])[-1][2].startswith('en attente'):
                _evenement(ws, j['nom'], 'Queued', 'en attente : les %d nœuds du cluster sont occupés'
                           % c['max_inst'])
        mn = c['min_inst'] if c['etat'] in ('Succeeded', 'Running') else 0
        ns = noeuds(ws, c['nom'])
        for _ in range(mn - len(ns)):
            _creer_noeud(ws, c)
        ns = noeuds(ws, c['nom'])
        surplus = len(ns) - mn
        for n in ns:
            if surplus <= 0:
                break
            if n['etat'] == 'inactif' and not n['job'] and t - n['depuis'] >= c['inactivite']:
                _liberer_noeud(n)
                surplus -= 1


def _boucle():
    dernier = 0
    while not _BOUCLE['stop']:
        try:
            _tour()
            if time.time() - dernier > 5:
                store.set_meta('battement', time.time())
                dernier = time.time()
        except Exception as e:  # noqa
            print('[ordonnanceur]', repr(e), file=sys.stderr)
        time.sleep(1)


def demarrer_ordonnanceur():
    _BOUCLE['stop'] = False
    if not _BOUCLE['thread'] or not _BOUCLE['thread'].is_alive():
        _BOUCLE['thread'] = threading.Thread(target=_boucle, daemon=True)
        _BOUCLE['thread'].start()


def reprise_apres_arret():
    """Au démarrage : jobs interrompus en échec, nœuds remis en cohérence avec le temps écoulé."""
    battement = store.meta('battement', time.time())
    for j in store.tous("SELECT * FROM jobs WHERE statut IN ('Preparing','Running','Finalizing')"):
        ws = {'id': j['ws']}
        _evenement(ws, j['nom'], 'Failed', 'interrompu : la plateforme a été arrêtée pendant le job')
        store.maj('jobs', {'ws': j['ws'], 'nom': j['nom']}, fin=battement,
                  erreur='Job interrompu : la plateforme a été arrêtée pendant son exécution. Relancez-le.')
    for c in store.tous('SELECT * FROM calculs'):
        ns = store.tous('SELECT * FROM noeuds WHERE ws=? AND calcul=? ORDER BY id', (c['ws'], c['nom']))
        for i, n in enumerate(ns):
            if i < c['min_inst']:   # nœuds permanents : ils ont « tourné » pendant l'arrêt
                store.maj('noeuds', {'id': n['id']}, etat='inactif', job=None, depuis=time.time())
            else:                   # nœuds en surplus : libérés après le délai d'inactivité
                _liberer_noeud(n, min(time.time(), battement + c['inactivite']))


def arret():
    _BOUCLE['stop'] = True
    for (ws_id, nom), p in list(PROCS_JOBS.items()):
        ANNULES.add((ws_id, nom))
        if p.get('conteneur'):
            subprocess.run(['docker', 'rm', '-f', p['conteneur']], capture_output=True)
        if p.get('pid'):
            processus.tuer(p['pid'])


# ------------------------------------------------------------------ préparation de l'environnement
def _deps_conda(conda_txt):
    """Renvoie (version python 'X.Y' ou None, liste des exigences pip)."""
    if not conda_txt:
        return None, []
    doc = yaml.safe_load(conda_txt) or {}
    py, deps = None, []
    for d in doc.get('dependencies') or []:
        if isinstance(d, dict) and 'pip' in d:
            deps += [str(x).split('#')[0].strip() for x in d['pip'] or []]
        elif isinstance(d, str):
            s = d.strip()
            nom = re.split(r'[=<>! ]', s, 1)[0]
            if nom == 'python':
                m = re.search(r'(\d+\.\d+)', s)
                py = m.group(1) if m else None
            elif nom == 'pip':
                continue
            else:
                m = re.match(r'^([\w.-]+)\s*=\s*([\w.*]+)$', s)
                deps.append('%s==%s' % (m.group(1), m.group(2)) if m else s)
    return py, [d for d in deps if d]


def _ecrire(journal, texte):
    with open(journal, 'a', encoding='utf-8') as f:
        f.write(texte.rstrip('\n') + '\n')


def verifier_env_local(env_row, journal):
    """Exécution « processus » : on vérifie que l'environnement Python courant contient les paquets demandés."""
    from importlib import metadata
    try:
        from packaging.requirements import Requirement
    except ImportError:
        Requirement = None
    py, deps = _deps_conda(env_row['conda'])
    _ecrire(journal, "[environnement] exécution locale (processus) : on utilise l'interpréteur %s (Python %d.%d)"
            % (sys.executable, sys.version_info[0], sys.version_info[1]))
    if py and py != '%d.%d' % sys.version_info[:2]:
        _ecrire(journal, "[environnement] avertissement : l'environnement demande Python %s, la machine a Python %d.%d"
                % ((py,) + tuple(sys.version_info[:2])))
    manquants = []
    for d in deps:
        if Requirement is None:
            break
        try:
            r = Requirement(d)
        except Exception:
            _ecrire(journal, '[environnement] exigence ignorée (illisible) : %s' % d)
            continue
        if r.name.lower().startswith('azureml'):
            _ecrire(journal, '[environnement] %s : ignoré (sert seulement à relier MLflow au cloud)' % r.name)
            continue
        try:
            v = metadata.version(r.name)
        except metadata.PackageNotFoundError:
            manquants.append(r.name)
            _ecrire(journal, '[environnement] MANQUANT : %s' % d)
            continue
        if r.specifier and not r.specifier.contains(v, prereleases=True):
            _ecrire(journal, '[environnement] avertissement : %s demandé, %s installé (on continue avec %s)'
                    % (d, v, v))
        else:
            _ecrire(journal, '[environnement] ok : %s %s' % (r.name, v))
    if manquants:
        raise ErreurPlateforme("Paquets absents de votre environnement Python : %s. Installez-les "
                               "(pip install %s) ou passez en exécution Docker." % (', '.join(manquants),
                                                                                   ' '.join(manquants)))


def image_env(ws, env_row, journal):
    """Exécution Docker : construit (une seule fois) l'image de l'environnement."""
    tag = 'amlocal/env-%s-%s:%s' % (re.sub(r'[^a-z0-9]+', '-', ws['nom'].lower()),
                                    re.sub(r'[^a-z0-9]+', '-', env_row['nom'].lower()),
                                    re.sub(r'[^a-zA-Z0-9_.-]+', '-', env_row['version']))
    if subprocess.run(['docker', 'image', 'inspect', tag], capture_output=True).returncode == 0:
        _ecrire(journal, '[environnement] image %s déjà construite : réutilisée' % tag)
        return tag
    args = ['docker', 'build', '-t', tag]
    if env_row['image'].startswith('build:'):
        b = store.jl(env_row['image'][6:], {})
        args += ['-f', str(Path(b['path']) / b.get('dockerfile_path', 'Dockerfile')), b['path']]
        _ecrire(journal, '[environnement] construction de l\'image depuis %s' % b['path'])
    else:
        py, deps = _deps_conda(env_row['conda'])
        py = py or '%d.%d' % sys.version_info[:2]
        base = env_row['image']
        if not base or base.startswith('mcr.microsoft.com/azureml'):
            _ecrire(journal, '[environnement] image de base %s remplacée par python:%s-slim (équivalent local)'
                    % (base or '(aucune)', py))
            base = 'python:%s-slim' % py
        deps = [d for d in deps if not d.lower().startswith('azureml')]
        ctx = Path(ws['dossier']) / 'images' / tag.replace('/', '_').replace(':', '_')
        ctx.mkdir(parents=True, exist_ok=True)
        opts, ca = processus.options_build(ctx)
        args += opts
        lignes = ['FROM %s' % base] + ca + ['ENV PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1']
        if deps:
            lignes.append('RUN python -m pip install --no-cache-dir ' + ' '.join(shlex.quote(d) for d in deps))
        (ctx / 'Dockerfile').write_text('\n'.join(lignes) + '\n', encoding='utf-8')
        _ecrire(journal, '[environnement] Dockerfile généré :\n    ' + '\n    '.join(lignes))
        args.append(str(ctx))
    _ecrire(journal, '[environnement] docker build (premier lancement : quelques minutes)…')
    with open(journal, 'a', encoding='utf-8') as f:
        r = subprocess.run(args, stdout=f, stderr=subprocess.STDOUT)
    if r.returncode != 0:
        raise ErreurPlateforme("La construction de l'image de l'environnement a échoué (voir le journal du job) : "
                               "c'est presque toujours une dépendance introuvable ou en conflit dans conda.yml.")
    return tag


# ------------------------------------------------------------------ exécution d'un job
def _commande(j, entrees, sorties, runtime, dossier):
    """Construit la liste d'arguments. Les chemins sont substitués après découpage (sûr pour Windows)."""
    jetons = shlex.split(j['commande'].replace('\n', ' '), posix=True)
    montages = []
    valeurs = {}
    for nom, e in entrees.items():
        if e['genre'] == 'valeur':
            valeurs['inputs.' + nom] = str(e['valeur'])
        elif runtime == 'docker':
            hote = Path(e['hote'])
            if e['type'] == 'uri_file':
                montages.append((str(hote.parent), '/mnt/inputs/%s' % nom))
                valeurs['inputs.' + nom] = '/mnt/inputs/%s/%s' % (nom, hote.name)
            else:
                montages.append((str(hote), '/mnt/inputs/%s' % nom))
                valeurs['inputs.' + nom] = '/mnt/inputs/%s' % nom
        else:
            valeurs['inputs.' + nom] = e['hote']
    for nom in sorties:
        d = dossier / 'outputs' / nom
        d.mkdir(parents=True, exist_ok=True)
        if runtime == 'docker':
            montages.append((str(d), '/mnt/outputs/%s' % nom))
            valeurs['outputs.' + nom] = '/mnt/outputs/%s' % nom
        else:
            valeurs['outputs.' + nom] = str(d)
    res = [re.sub(r'\$\{\{\s*([\w.]+)\s*\}\}', lambda m: valeurs[m.group(1)], t) for t in jetons]
    if res and res[0] in ('python', 'python3', 'py') and len(res) > 1 and res[1].endswith('.py'):
        lanceur = '/mnt/amlocal/lanceur.py' if runtime == 'docker' else str(LANCEUR)
        res = [res[0] if runtime == 'docker' else sys.executable, lanceur] + res[1:]
    elif res and res[0] in ('python', 'python3', 'py') and runtime != 'docker':
        res[0] = sys.executable
    return res, montages


def _executer(ws_id, nom):
    ws = store.un('SELECT * FROM workspaces WHERE id=?', (ws_id,))
    j = job(ws, nom)
    dossier = dossier_job(ws, nom)
    (dossier / 'user_logs').mkdir(parents=True, exist_ok=True)
    journal = str(dossier / 'user_logs' / 'std_log.txt')
    runtime = j['execution']
    statut_final, erreur = 'Failed', None
    run_id = None
    cli = None
    try:
        e = store.jl(j['entrees'], {})
        entrees, sorties, variables = e.get('entrees', {}), e.get('sorties', {}), e.get('variables', {})
        n_env, v_env = j['environnement'].rsplit(':', 1)
        env_row = espaces.environnement(ws, n_env, v_env)
        _ecrire(journal, '[plateforme] job %s — exécution %s — calcul %s' % (nom, runtime, j['calcul']))
        time.sleep(config.DELAI_PREPARATION)
        if runtime == 'docker':
            ok, msg = processus.docker_disponible()
            if not ok:
                raise ErreurPlateforme('Exécution Docker impossible : %s.' % msg)
            image = image_env(ws, env_row, journal)
        else:
            verifier_env_local(env_row, journal)
        # instantané du code (comme l'envoi du dossier code vers le cloud)
        code = dossier / 'code'
        if j['code']:
            src = Path(j['code'])
            ignore = shutil.ignore_patterns('.git', '__pycache__', 'mlruns', '.venv', 'venv', '*.db', '.dvc',
                                            'node_modules')
            if src.is_dir():
                shutil.copytree(src, code, ignore=ignore, dirs_exist_ok=True)
            else:
                code.mkdir(exist_ok=True)
                shutil.copy2(src, code / src.name)
        else:
            code.mkdir(exist_ok=True)
        cli = espaces.client(ws)
        exp = cli.get_experiment_by_name(j['experience'])
        eid = exp.experiment_id if exp else cli.create_experiment(j['experience'])
        run = cli.create_run(eid, run_name=j['nom_affiche'], tags={
            'amlocal.job': nom, 'mlflow.user': espaces.compte()['user']['name'],
            'calcul': j['calcul'], 'environnement': j['environnement'], 'execution': runtime})
        run_id = run.info.run_id
        store.maj('jobs', {'ws': ws_id, 'nom': nom}, run_id=run_id)
        args, montages = _commande(j, entrees, sorties, runtime, dossier)
        env = dict(os.environ)
        env.update({str(k): str(v) for k, v in variables.items()})
        env.update({'MLFLOW_EXPERIMENT_NAME': j['experience'], 'MLFLOW_RUN_ID': run_id,
                    'MLFLOW_DISABLE_AGENT_HINT': '1', 'PYTHONUNBUFFERED': '1', 'PYTHONIOENCODING': 'utf-8',
                    'AZUREML_RUN_ID': nom, 'AMLOCAL_JOB': nom, 'GIT_PYTHON_REFRESH': 'quiet'})
        if (ws_id, nom) in ANNULES:
            raise InterruptedError
        _evenement(ws, nom, 'Running', 'exécution de la commande')
        store.maj('jobs', {'ws': ws_id, 'nom': nom}, debut=time.time())
        _ecrire(journal, '[plateforme] commande : %s' % ' '.join(args))
        _ecrire(journal, '-' * 70)
        if runtime == 'docker':
            conteneur = 'amlocal-job-' + nom
            dargs = ['docker', 'run', '--rm', '--name', conteneur, '-v', '%s:/mnt/code' % code,
                     '-v', '%s:/mnt/amlocal/lanceur.py:ro' % LANCEUR, '-w', '/mnt/code', '-e', 'HOME=/tmp']
            for h, c in montages:
                dargs += ['-v', '%s:%s' % (h, c)]
            if config.LINUX:
                dargs += ['--network', 'host', '--user', '%d:%d' % (os.getuid(), os.getgid())]
                uri = 'http://127.0.0.1:%s' % ws['port_mlflow']
            else:
                dargs += ['--add-host', 'host.docker.internal:host-gateway']
                uri = 'http://host.docker.internal:%s' % ws['port_mlflow']
            for k in ('MLFLOW_EXPERIMENT_NAME', 'MLFLOW_RUN_ID', 'MLFLOW_DISABLE_AGENT_HINT', 'PYTHONUNBUFFERED',
                      'AZUREML_RUN_ID', 'AMLOCAL_JOB', 'GIT_PYTHON_REFRESH'):
                dargs += ['-e', '%s=%s' % (k, env[k])]
            for k, v in variables.items():
                dargs += ['-e', '%s=%s' % (k, v)]
            dargs += ['-e', 'MLFLOW_TRACKING_URI=' + uri, image] + args
            p = processus.lancer(dargs, journal)
            PROCS_JOBS[(ws_id, nom)] = {'pid': p.pid, 'conteneur': conteneur}
        else:
            env['MLFLOW_TRACKING_URI'] = espaces.uri_mlflow(ws)
            p = processus.lancer(args, journal, env=env, cwd=str(code))
            PROCS_JOBS[(ws_id, nom)] = {'pid': p.pid}
        code_retour = p.wait()
        _ecrire(journal, '-' * 70)
        if (ws_id, nom) in ANNULES:
            raise InterruptedError
        _evenement(ws, nom, 'Finalizing', 'envoi des sorties')
        sortie_dossier = code / 'outputs'
        if sortie_dossier.is_dir() and any(sortie_dossier.iterdir()):
            cli.log_artifacts(run_id, str(sortie_dossier), 'outputs')
        for s in sorties:
            d = dossier / 'outputs' / s
            if d.is_dir() and any(d.iterdir()):
                cli.log_artifacts(run_id, str(d), 'outputs/' + s)
        if code_retour == 0:
            statut_final = 'Completed'
        else:
            lignes = processus.fin_du_fichier(journal, 12)
            erreur = 'La commande s\'est terminée avec le code %d. Fin du journal :\n%s' % (code_retour,
                                                                                         '\n'.join(lignes))
    except InterruptedError:
        statut_final, erreur = 'Canceled', 'Job annulé.'
    except ErreurPlateforme as e:
        erreur = e.message
        _ecrire(journal, '[plateforme] ÉCHEC : ' + e.message)
    except Exception as e:  # noqa
        erreur = 'Erreur de la plateforme : %r' % e
        _ecrire(journal, '[plateforme] ' + erreur)
    finally:
        PROCS_JOBS.pop((ws_id, nom), None)
        ANNULES.discard((ws_id, nom))
        if run_id and cli:
            try:
                r = cli.get_run(run_id)
                if r.info.status in ('RUNNING', 'SCHEDULED'):
                    cli.set_terminated(run_id, 'FINISHED' if statut_final == 'Completed' else
                                       ('KILLED' if statut_final == 'Canceled' else 'FAILED'))
            except Exception:
                pass
        store.maj('jobs', {'ws': ws_id, 'nom': nom}, fin=time.time(), erreur=erreur)
        _evenement(ws, nom, statut_final, erreur.splitlines()[0] if erreur else 'terminé')
        _ecrire(journal, '[plateforme] statut final : %s' % statut_final)
        n = store.un('SELECT * FROM noeuds WHERE ws=? AND job=?', (ws_id, nom))
        if n:
            store.maj('noeuds', {'id': n['id']}, etat='inactif', job=None, depuis=time.time())


# ------------------------------------------------------------------ métriques et journaux d'un job
def journal_job(ws, nom, depuis=0):
    chemin = dossier_job(ws, nom) / 'user_logs' / 'std_log.txt'
    try:
        with open(chemin, 'rb') as f:
            f.seek(depuis)
            data = f.read()
        return data.decode('utf-8', 'replace'), depuis + len(data)
    except OSError:
        return '', depuis


def details_run(ws, j):
    if not j['run_id']:
        return None
    try:
        c = espaces.client(ws)
        r = c.get_run(j['run_id'])
    except Exception:
        return None
    historiques = {}
    for cle in r.data.metrics:
        try:
            h = c.get_metric_history(j['run_id'], cle)
            if len(h) > 1:
                historiques[cle] = [(m.step, m.value) for m in sorted(h, key=lambda m: (m.step, m.timestamp))]
        except Exception:
            pass
    artefacts = []

    def parcourir(chemin, profondeur=0):
        if profondeur > 2:
            return
        for a in c.list_artifacts(j['run_id'], chemin):
            artefacts.append((a.path, a.is_dir, a.file_size))
            if a.is_dir:
                parcourir(a.path, profondeur + 1)
    try:
        parcourir(None)
    except Exception:
        pass
    modeles = {}
    try:   # un même nom peut être journalisé deux fois (autolog + log_model) : on garde le plus récent
        for m in sorted(c.search_logged_models(experiment_ids=[r.info.experiment_id],
                                               filter_string="source_run_id='%s'" % j['run_id']),
                        key=lambda m: m.creation_timestamp or 0):
            modeles[m.name] = {'nom': m.name, 'id': m.model_id}
    except Exception:
        pass
    modeles = list(modeles.values())
    return {'metriques': dict(r.data.metrics), 'parametres': dict(r.data.params), 'historiques': historiques,
            'artefacts': artefacts, 'modeles': modeles, 'experience_id': r.info.experiment_id,
            'statut_mlflow': r.info.status}
