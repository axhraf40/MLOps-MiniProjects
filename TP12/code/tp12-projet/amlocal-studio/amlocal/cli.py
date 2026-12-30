"""Commande « amlocal » : mêmes sous-commandes et mêmes fichiers YAML que la CLI de la plateforme managée.

    az ml job create -f job.yml --stream      ->   amlocal ml job create -f job.yml --stream
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import requests
import yaml

from . import config

COLONNES = {
    'group': [('Name', 'name'), ('Location', 'location'), ('Status', 'properties.provisioningState')],
    'workspace': [('Name', 'name'), ('Location', 'location'), ('ResourceGroup', 'resource_group'),
                  ('State', 'provisioning_state')],
    'compute': [('Name', 'name'), ('Type', 'type'), ('Size', 'size'), ('Min', 'min_instances'),
                ('Max', 'max_instances'), ('Nodes', 'current_node_count'), ('State', 'provisioning_state')],
    'data': [('Name', 'name'), ('Version', 'version'), ('Type', 'type'), ('Created', 'creation_context.created_at')],
    'environment': [('Name', 'name'), ('Version', 'version'), ('Image', 'image')],
    'job': [('Name', 'name'), ('Status', 'status'), ('Experiment', 'experiment_name'), ('Compute', 'compute'),
            ('Created', 'creation_context.created_at')],
    'model': [('Name', 'name'), ('Version', 'version'), ('Type', 'type'), ('Job', 'job_name')],
    'endpoint': [('Name', 'name'), ('State', 'provisioning_state'), ('Traffic', 'traffic'),
                 ('ScoringUri', 'scoring_uri')],
    'deployment': [('Name', 'name'), ('Endpoint', 'endpoint_name'), ('Model', 'model'),
                   ('Instances', 'instance_count'), ('State', 'provisioning_state')],
    'node': [('NodeId', 'node_id'), ('State', 'node_state'), ('Job', 'run_id'), ('Since', 'since')],
}


class ErreurCli(Exception):
    pass


# ------------------------------------------------------------------ accès à la plateforme
def appel(methode, chemin, corps=None, params=None):
    url = config.URL + '/api' + chemin
    try:
        r = requests.request(methode, url, json=corps, params=params, timeout=600)
    except requests.ConnectionError:
        raise ErreurCli("La plateforme ne répond pas sur %s.\nLancez-la dans un autre terminal : amlocal start"
                        % config.URL)
    try:
        data = r.json()
    except ValueError:
        data = None
    if r.status_code >= 400:
        msg = (data or {}).get('error', {}).get('message') if isinstance(data, dict) else None
        raise ErreurCli(msg or 'Erreur HTTP %d sur %s' % (r.status_code, chemin))
    return data


def defauts():
    return config.lire_config().get('defaults', {})


def ws_chemin(a):
    d = defauts()
    g = getattr(a, 'resource_group', None) or d.get('group')
    w = getattr(a, 'workspace_name', None) or d.get('workspace')
    if not g:
        raise ErreurCli("Groupe de ressources manquant : ajoutez -g GROUPE ou définissez une valeur par défaut "
                        "(amlocal configure --defaults group=GROUPE workspace=WORKSPACE).")
    if not w:
        raise ErreurCli("Espace de travail manquant : ajoutez -w WORKSPACE ou définissez une valeur par défaut "
                        "(amlocal configure --defaults group=GROUPE workspace=WORKSPACE).")
    return '/groupes/%s/workspaces/%s' % (g, w)


def lire_yaml(fichier):
    p = Path(fichier)
    if not p.is_file():
        raise ErreurCli("Fichier introuvable : %s" % fichier)
    brut = p.read_bytes()
    for enc in ('utf-8-sig', 'utf-16', 'latin-1'):
        try:
            texte = brut.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    try:
        doc = yaml.safe_load(texte)
    except yaml.YAMLError as e:
        raise ErreurCli("%s n'est pas un YAML valide :\n%s" % (fichier, e))
    if not isinstance(doc, dict):
        raise ErreurCli("%s ne contient pas une description YAML (clé: valeur)." % fichier)
    return doc, str(p.resolve().parent), p.name


def appliquer_set(doc, affectations):
    for aff in affectations or []:
        if '=' not in aff:
            raise ErreurCli("--set attend cle=valeur (par exemple inputs.max_depth=8), reçu « %s »." % aff)
        chemin, valeur = aff.split('=', 1)
        cles = chemin.split('.')
        cible = doc
        for k in cles[:-1]:
            if not isinstance(cible.get(k), dict):
                cible[k] = {}
            cible = cible[k]
        cible[cles[-1]] = yaml.safe_load(valeur) if valeur != '' else ''
    return doc


def confirmer(a, message):
    if getattr(a, 'yes', False):
        return
    rep = input('%s\nÊtes-vous sûr de vouloir effectuer cette opération ? (y/n): ' % message).strip().lower()
    if rep not in ('y', 'o', 'yes', 'oui'):
        raise ErreurCli('Opération annulée.')


def patienter(lire, terminal, etat_de, texte='Running'):
    t0 = time.time()
    i = 0
    while True:
        obj = lire()
        etat = etat_de(obj)
        if etat in terminal:
            if sys.stderr.isatty():
                sys.stderr.write('\r' + ' ' * 40 + '\r')
            return obj
        if sys.stderr.isatty():
            sys.stderr.write('\r%s %s %s' % ('-\\|/'[i % 4], texte, '.' * (1 + i % 3) + '   '))
            sys.stderr.flush()
        i += 1
        time.sleep(1)
        if time.time() - t0 > 1800:
            raise ErreurCli('Délai dépassé.')


# ------------------------------------------------------------------ affichage
def obtenir(obj, chemin):
    for k in chemin.split('.'):
        if isinstance(obj, dict):
            obj = obj.get(k)
        else:
            return None
    return obj


def texte_cellule(v):
    if v is None:
        return ''
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False)
    return str(v)


def table(lignes, colonnes):
    largeurs = [max([len(t)] + [len(texte_cellule(obtenir(l, c))) for l in lignes]) for t, c in colonnes]
    out = ['  '.join(t.ljust(w) for (t, _), w in zip(colonnes, largeurs)).rstrip(),
           '  '.join('-' * w for w in largeurs)]
    for l in lignes:
        out.append('  '.join(texte_cellule(obtenir(l, c)).ljust(w) for (_, c), w in zip(colonnes, largeurs)).rstrip())
    return '\n'.join(out)


def afficher(res, a, genre=None):
    if res is None:
        return
    fmt = getattr(a, 'output', None) or 'json'
    if getattr(a, 'query', None):
        import jmespath
        res = jmespath.search(a.query, res)
        genre = None
    if fmt == 'none':
        return
    if fmt in ('json', 'jsonc'):
        print(json.dumps(res, indent=2, ensure_ascii=False))
    elif fmt in ('yaml', 'yamlc'):
        print(yaml.safe_dump(res, allow_unicode=True, sort_keys=False).rstrip())
    elif fmt == 'tsv':
        if isinstance(res, list):
            for l in res:
                print('\t'.join(texte_cellule(v) for v in (l.values() if isinstance(l, dict) else [l])))
        elif isinstance(res, dict):
            print('\t'.join(texte_cellule(v) for v in res.values()))
        else:
            print(texte_cellule(res))
    elif fmt == 'table':
        lignes = res if isinstance(res, list) else [res]
        if not lignes:
            return
        if genre and isinstance(lignes[0], dict):
            print(table(lignes, COLONNES[genre]))
        elif isinstance(lignes[0], dict):
            cles = [k for k in lignes[0] if not isinstance(lignes[0][k], (dict, list))] or list(lignes[0])
            print(table(lignes, [(k[:1].upper() + k[1:], k) for k in cles]))
        else:
            print('Result\n------\n' + '\n'.join(texte_cellule(l) for l in lignes))


# ------------------------------------------------------------------ commandes générales
def c_start(a):
    from . import serveur
    return serveur.lancer(a.port, a.runtime, a.open)


def c_login(a):
    print("Connexion locale : aucun compte, aucune carte bancaire. Les coûts affichés sont simulés.",
          file=sys.stderr)
    return [appel('GET', '/compte')]


def c_logout(a):
    print('Déconnecté (rien à faire en local).', file=sys.stderr)


def c_account(a):
    return appel('GET', '/compte')


def c_account_list(a):
    return [appel('GET', '/compte')]


def c_extension(a):
    print("L'extension « %s » est déjà intégrée à amlocal." % (a.name or 'ml'), file=sys.stderr)


def c_version(a):
    return {'amlocal': config.VERSION, 'plateforme': (appel('GET', '/sante') or {}).get('version')}


def c_configure(a):
    cfg = config.lire_config()
    d = cfg.setdefault('defaults', {})
    if a.defaults:
        for aff in a.defaults:
            if '=' not in aff:
                raise ErreurCli("--defaults attend cle=valeur, par exemple workspace=mlw-tp group=rg-tp-mlops")
            k, v = aff.split('=', 1)
            if k not in ('workspace', 'group', 'location'):
                raise ErreurCli("Valeur par défaut inconnue « %s » : workspace, group ou location." % k)
            if v:
                d[k] = v
            else:
                d.pop(k, None)
        config.ecrire_config(cfg)
    if a.list_defaults or not a.defaults:
        return [{'name': k, 'source': str(config.FICHIER_CONFIG), 'value': v} for k, v in d.items()]


def c_parametres(a):
    return appel('PUT', '/parametres', {'execution': a.runtime})


def c_diagnostic(a):
    """Vérifie l'installation sur la machine de l'étudiant (ne nécessite pas que la plateforme tourne)."""
    from importlib import metadata
    from . import processus
    ok = True
    print('Python       : %s (%s)' % (sys.version.split()[0], sys.executable))
    if sys.version_info < (3, 10):
        print('  -> Python 3.10 ou plus récent est nécessaire.')
        ok = False
    for paquet in ('mlflow', 'scikit-learn', 'pandas', 'flask', 'pyyaml', 'jmespath', 'requests'):
        try:
            print('%-13s: %s' % (paquet, metadata.version(paquet)))
        except metadata.PackageNotFoundError:
            print('%-13s: ABSENT  -> pip install %s' % (paquet, paquet))
            ok = False
    d_ok, d_msg = processus.docker_disponible()
    print('Docker       : %s%s' % (d_msg, '' if d_ok else '  (facultatif : seulement pour l\'exécution docker)'))
    print('Données      : %s' % config.HOME)
    try:
        config.HOME.mkdir(parents=True, exist_ok=True)
        (config.HOME / '.test').write_text('ok')
        (config.HOME / '.test').unlink()
    except OSError as e:
        print('  -> dossier non accessible en écriture : %s' % e)
        ok = False
    if processus.repond(config.URL + '/api/sante'):
        print('Plateforme   : démarrée sur %s' % config.URL)
    else:
        try:
            libre = processus.port_libre(config.PORT) == config.PORT
        except RuntimeError:
            libre = False
        if not libre:
            print('  -> le port %d est pris par un autre programme : définissez AMLOCAL_PORT=8801 '
                  'avant amlocal start et avant chaque commande' % config.PORT)
        print('Plateforme   : arrêtée (lancez « amlocal start » dans un autre terminal)')
    print('\nInstallation %s.' % ('correcte' if ok else 'INCOMPLÈTE : corrigez les lignes marquées ->'))
    return 0 if ok else 1


def c_couts(a):
    return appel('GET', '/couts')


# ------------------------------------------------------------------ groupes et workspaces
def c_group_create(a):
    return appel('PUT', '/groupes/%s' % a.name, {'region': a.location or defauts().get('location')})


def c_group_list(a):
    return appel('GET', '/groupes')


def c_group_show(a):
    return appel('GET', '/groupes/%s' % a.name)


def c_group_exists(a):
    return any(g['name'] == a.name for g in appel('GET', '/groupes'))


def c_group_delete(a):
    appel('GET', '/groupes/%s' % a.name)
    confirmer(a, "Le groupe « %s » et TOUTES ses ressources seront supprimés." % a.name)
    appel('DELETE', '/groupes/%s' % a.name, params={'attendre': '0' if a.no_wait else '1'})


def c_ws_create(a):
    g = a.resource_group or defauts().get('group')
    if not g:
        raise ErreurCli('Groupe de ressources manquant : -g GROUPE.')
    print("Création de l'espace de travail (stockage, registre et serveur MLflow)…", file=sys.stderr)
    return appel('PUT', '/groupes/%s/workspaces/%s' % (g, a.name), {'region': a.location})


def c_ws_list(a):
    return appel('GET', '/workspaces', params={'groupe': a.resource_group} if a.resource_group else None)


def c_ws_show(a):
    a.workspace_name = a.name or a.workspace_name
    return appel('GET', ws_chemin(a))


def c_ws_delete(a):
    a.workspace_name = a.name
    chemin = ws_chemin(a)
    confirmer(a, "L'espace de travail « %s » et son contenu seront supprimés." % a.name)
    appel('DELETE', chemin)


# ------------------------------------------------------------------ calcul
def c_compute_create(a):
    doc, base, nom_f = ({}, '.', 'paramètres')
    if a.file:
        doc, base, nom_f = lire_yaml(a.file)
    for cle, val in (('name', a.name), ('type', a.type), ('size', a.size), ('min_instances', a.min_instances),
                     ('max_instances', a.max_instances), ('idle_time_before_scale_down', a.idle_time_before_scale_down)):
        if val is not None:
            doc[cle] = val
    if 'type' in doc:
        doc['type'] = str(doc['type']).lower()
    return appel('POST', ws_chemin(a) + '/calculs', {'doc': doc, 'fichier': nom_f})


def c_compute_list(a):
    return appel('GET', ws_chemin(a) + '/calculs')


def c_compute_show(a):
    return appel('GET', ws_chemin(a) + '/calculs/' + a.name)


def c_compute_update(a):
    return appel('PATCH', ws_chemin(a) + '/calculs/' + a.name, {
        'min_instances': a.min_instances, 'max_instances': a.max_instances,
        'idle_time_before_scale_down': a.idle_time_before_scale_down})


def c_compute_delete(a):
    chemin = ws_chemin(a)
    confirmer(a, "La ressource de calcul « %s » sera supprimée." % a.name)
    appel('DELETE', chemin + '/calculs/' + a.name)


def c_compute_start(a):
    return appel('POST', ws_chemin(a) + '/calculs/%s/start' % a.name)


def c_compute_stop(a):
    return appel('POST', ws_chemin(a) + '/calculs/%s/stop' % a.name)


def c_compute_nodes(a):
    return appel('GET', ws_chemin(a) + '/calculs/%s/noeuds' % a.name)


# ------------------------------------------------------------------ données, environnements
def c_data_create(a):
    doc, base = {}, os.getcwd()
    if a.file:
        doc, base, _ = lire_yaml(a.file)
    nom = a.name or doc.get('name')
    chemin = a.path or doc.get('path')
    if not nom or not chemin:
        raise ErreurCli('Précisez --name et --path (ou un fichier -f data.yml).')
    if not str(chemin).startswith('azureml:'):
        chemin = str((Path(base) / chemin).resolve())
    return appel('POST', ws_chemin(a) + '/donnees', {
        'nom': nom, 'version': a.version or doc.get('version'), 'type': a.type or doc.get('type'), 'chemin': chemin,
        'description': a.description or doc.get('description')})


def c_data_list(a):
    return appel('GET', ws_chemin(a) + '/donnees', params={'nom': a.name} if a.name else None)


def c_data_show(a):
    return appel('GET', ws_chemin(a) + '/donnees/' + a.name, params={'version': a.version or a.label})


def c_env_create(a):
    if not a.file:
        raise ErreurCli('Précisez le fichier de l\'environnement : -f env.yml')
    doc, base, nom_f = lire_yaml(a.file)
    if a.name:
        doc['name'] = a.name
    return appel('POST', ws_chemin(a) + '/environnements', {'doc': doc, 'base': base, 'fichier': nom_f,
                                                            'version': a.version})


def c_env_list(a):
    return appel('GET', ws_chemin(a) + '/environnements')


def c_env_show(a):
    return appel('GET', ws_chemin(a) + '/environnements/' + a.name, params={'version': a.version or a.label})


# ------------------------------------------------------------------ jobs
def c_job_create(a):
    doc, base, nom_f = lire_yaml(a.file)
    appliquer_set(doc, a.set)
    j = appel('POST', ws_chemin(a) + '/jobs', {'doc': doc, 'base': base, 'nom': a.name, 'fichier': nom_f})
    if a.stream:
        a.name = j['name']
        return c_job_stream(a)
    return j


def c_job_stream(a):
    chemin = ws_chemin(a) + '/jobs/' + a.name
    j = appel('GET', chemin)
    web = j['services']['Studio']['endpoint']
    print('RunId: %s\nWeb View: %s\n' % (j['name'], web))
    print('Streaming user_logs/std_log.txt\n' + '=' * 31 + '\n')
    pos, vus = 0, 0
    while True:
        r = appel('GET', chemin + '/journal', params={'depuis': pos})
        for t, statut, msg in r['evenements'][vus:]:
            print('[%s] %s%s' % (time.strftime('%H:%M:%S', time.localtime(t)), statut, ' — ' + msg if msg else ''),
                  flush=True)
        vus = len(r['evenements'])
        if r['texte']:
            sys.stdout.write(r['texte'])
            sys.stdout.flush()
        pos = r['position']
        if r['statut'] in ('Completed', 'Failed', 'Canceled'):
            fin = appel('GET', chemin + '/journal', params={'depuis': pos})
            if fin['texte']:
                sys.stdout.write(fin['texte'])
            break
        time.sleep(1)
    print('\nExecution Summary\n=================\nRunId: %s\nWeb View: %s' % (j['name'], web))
    if r['statut'] != 'Completed':
        detail = appel('GET', chemin)
        raise ErreurCli('Le job %s s\'est terminé avec le statut %s.\n%s' % (j['name'], r['statut'],
                                                                           detail.get('error') or ''))
    return None


def c_job_list(a):
    return appel('GET', ws_chemin(a) + '/jobs', params={'max': a.max_results} if a.max_results else None)


def c_job_show(a):
    return appel('GET', ws_chemin(a) + '/jobs/' + a.name)


def c_job_cancel(a):
    return appel('POST', ws_chemin(a) + '/jobs/%s/annuler' % a.name)


# ------------------------------------------------------------------ modèles
def c_model_create(a):
    doc, base = {}, os.getcwd()
    if a.file:
        doc, base, _ = lire_yaml(a.file)
    nom = a.name or doc.get('name')
    chemin = a.path or doc.get('path')
    if not nom or not chemin:
        raise ErreurCli('Précisez --name et --path (ou un fichier -f model.yml).')
    if not any(str(chemin).startswith(p) for p in ('azureml://', 'runs:/', 'models:/')):
        chemin = str((Path(base) / chemin).resolve())
    r = appel('POST', ws_chemin(a) + '/modeles', {'nom': nom, 'chemin': chemin, 'type': a.type or doc.get('type'),
                                                   'version': a.version or doc.get('version'),
                                                   'description': a.description or doc.get('description')})
    if r.get('avertissement'):
        print('Avertissement : ' + r.pop('avertissement'), file=sys.stderr)
    return r


def c_model_list(a):
    if a.name:
        return appel('GET', ws_chemin(a) + '/modeles/%s/versions' % a.name)
    return appel('GET', ws_chemin(a) + '/modeles')


def c_model_show(a):
    return appel('GET', ws_chemin(a) + '/modeles/' + a.name, params={'version': a.version or a.label})


# ------------------------------------------------------------------ points de terminaison
def c_ep_create(a):
    doc, nom_f = {}, 'paramètres'
    if a.file:
        doc, _, nom_f = lire_yaml(a.file)
    if a.name:
        doc['name'] = a.name
    if a.auth_mode:
        doc['auth_mode'] = a.auth_mode
    chemin = ws_chemin(a)
    e = appel('POST', chemin + '/endpoints', {'doc': doc, 'fichier': nom_f})
    if a.no_wait:
        return e
    return patienter(lambda: appel('GET', chemin + '/endpoints/' + e['name']), ('Succeeded', 'Failed'),
                     lambda o: o['provisioning_state'])


def c_ep_list(a):
    return appel('GET', ws_chemin(a) + '/endpoints')


def c_ep_show(a):
    return appel('GET', ws_chemin(a) + '/endpoints/' + a.name)


def c_ep_update(a):
    corps = {}
    if a.traffic:
        corps['trafic'] = ' '.join(a.traffic)
    if a.file:
        doc, _, _ = lire_yaml(a.file)
        if doc.get('traffic'):
            corps['trafic'] = doc['traffic']
        if doc.get('description'):
            corps['description'] = doc['description']
    if not corps:
        raise ErreurCli("Rien à mettre à jour : utilisez --traffic 'bleu=90 vert=10'.")
    return appel('PATCH', ws_chemin(a) + '/endpoints/' + a.name, corps)


def c_ep_delete(a):
    chemin = ws_chemin(a)
    confirmer(a, "Le point de terminaison « %s » et tous ses déploiements seront supprimés." % a.name)
    appel('DELETE', chemin + '/endpoints/' + a.name)


def c_ep_cles(a):
    return appel('GET', ws_chemin(a) + '/endpoints/%s/cles' % a.name)


def c_ep_regen(a):
    return appel('POST', ws_chemin(a) + '/endpoints/%s/cles' % a.name, {'type': a.key_type})


def c_ep_invoke(a):
    chemin = ws_chemin(a)
    e = appel('GET', chemin + '/endpoints/' + a.name)
    cles = appel('GET', chemin + '/endpoints/%s/cles' % a.name)
    p = Path(a.request_file)
    if not p.is_file():
        raise ErreurCli('Fichier de requête introuvable : %s' % a.request_file)
    entetes = {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + cles['primaryKey']}
    if a.deployment_name:
        entetes['azureml-model-deployment'] = a.deployment_name
    brut = p.read_bytes()
    for enc in ('utf-8-sig', 'utf-16'):
        try:
            brut = brut.decode(enc).encode('utf-8')
            break
        except UnicodeDecodeError:
            continue
    r = requests.post(e['scoring_uri'], data=brut, headers=entetes, timeout=120)
    if r.status_code >= 400:
        raise ErreurCli('Appel refusé (HTTP %d) : %s' % (r.status_code, r.text))
    print(r.text)
    return None


# ------------------------------------------------------------------ déploiements
def c_dep_create(a):
    doc, _, nom_f = lire_yaml(a.file)
    if a.name:
        doc['name'] = a.name
    if a.endpoint_name:
        doc['endpoint_name'] = a.endpoint_name
    chemin = ws_chemin(a)
    d = appel('POST', chemin + '/deploiements', {'doc': doc, 'tout_le_trafic': a.all_traffic, 'fichier': nom_f})
    if a.no_wait:
        return d
    print('Déploiement « %s » : téléchargement du modèle et démarrage des instances…' % d['name'], file=sys.stderr)
    fin = patienter(lambda: appel('GET', chemin + '/endpoints/%s/deploiements/%s' % (d['endpoint_name'], d['name'])),
                    ('Succeeded', 'Failed'), lambda o: o['provisioning_state'])
    if fin['provisioning_state'] == 'Failed':
        raise ErreurCli('Le déploiement a échoué :\n%s\nJournaux : amlocal ml online-deployment get-logs -n %s -e %s'
                        % (fin.get('error'), d['name'], d['endpoint_name']))
    if a.all_traffic:
        time.sleep(0.5)
    return fin


def c_dep_list(a):
    return appel('GET', ws_chemin(a) + '/endpoints/%s/deploiements' % a.endpoint_name)


def c_dep_show(a):
    return appel('GET', ws_chemin(a) + '/endpoints/%s/deploiements/%s' % (a.endpoint_name, a.name))


def c_dep_delete(a):
    chemin = ws_chemin(a)
    confirmer(a, "Le déploiement « %s » sera supprimé." % a.name)
    appel('DELETE', chemin + '/endpoints/%s/deploiements/%s' % (a.endpoint_name, a.name))


def c_dep_logs(a):
    r = appel('GET', ws_chemin(a) + '/endpoints/%s/deploiements/%s/journaux' % (a.endpoint_name, a.name),
              params={'lignes': a.lines})
    print(r['journaux'])


# ------------------------------------------------------------------ construction de l'analyseur
def construire():
    sortie = argparse.ArgumentParser(add_help=False)
    sortie.add_argument('-o', '--output', choices=['json', 'jsonc', 'table', 'tsv', 'yaml', 'yamlc', 'none'])
    sortie.add_argument('--query', help='requête JMESPath appliquée au résultat')
    sortie.add_argument('--only-show-errors', action='store_true', help=argparse.SUPPRESS)
    sortie.add_argument('--debug', action='store_true', help=argparse.SUPPRESS)
    wsp = argparse.ArgumentParser(add_help=False)
    wsp.add_argument('-w', '--workspace-name')
    wsp.add_argument('-g', '--resource-group')
    oui = argparse.ArgumentParser(add_help=False)
    oui.add_argument('-y', '--yes', action='store_true', help='ne pas demander de confirmation')
    attente = argparse.ArgumentParser(add_help=False)
    attente.add_argument('--no-wait', action='store_true', help="rendre la main sans attendre la fin")

    p = argparse.ArgumentParser(prog='amlocal', description="%s : la plateforme ML du TP 12, en local, gratuite. "
                                                           "Mêmes commandes que « az », en remplaçant az par amlocal."
                                % config.NOM)
    sp = p.add_subparsers(title='commandes')

    def cmd(parent, nom, fonction, aide, genre=None, parents=(sortie,)):
        c = parent.add_parser(nom, help=aide, description=aide, parents=list(parents))
        c.set_defaults(action=fonction, genre=genre)
        return c

    c = cmd(sp, 'start', c_start, 'démarrer la plateforme (studio web + API)', parents=())
    c.add_argument('--port', type=int)
    c.add_argument('--runtime', choices=['process', 'docker'], help='exécution des jobs et déploiements')
    c.add_argument('--open', action='store_true', help='ouvrir le studio dans le navigateur')
    cmd(sp, 'login', c_login, 'connexion (fictive : rien à saisir)')
    cmd(sp, 'logout', c_logout, 'déconnexion (fictive)')
    cmd(sp, 'version', c_version, 'version de la plateforme')
    acc = sp.add_parser('account', help="abonnement (local)").add_subparsers()
    cmd(acc, 'show', c_account, "afficher l'abonnement local")
    cmd(acc, 'list', c_account_list, "lister les abonnements")
    ext = sp.add_parser('extension', help='extensions (déjà intégrées)').add_subparsers()
    for n in ('add', 'update', 'show', 'remove'):
        c = cmd(ext, n, c_extension, 'sans effet : l\'extension ml est intégrée')
        c.add_argument('-n', '--name')
        c.add_argument('-y', '--yes', action='store_true')
        c.add_argument('--upgrade', action='store_true')
    c = cmd(sp, 'configure', c_configure, 'valeurs par défaut (workspace, group)', parents=(sortie,))
    c.add_argument('-d', '--defaults', nargs='+', metavar='CLE=VALEUR')
    c.add_argument('-l', '--list-defaults', action='store_true')
    c = cmd(sp, 'runtime', c_parametres, "choisir l'exécution des jobs et déploiements : process ou docker")
    c.add_argument('runtime', choices=['process', 'docker'])
    cmd(sp, 'costs', c_couts, 'coût simulé : total, crédit restant, détail par ressource')
    cmd(sp, 'diagnostic', c_diagnostic, "vérifier l'installation (Python, paquets, Docker, port)", parents=())

    grp = sp.add_parser('group', help='groupes de ressources').add_subparsers()
    c = cmd(grp, 'create', c_group_create, 'créer un groupe de ressources', 'group')
    c.add_argument('-n', '--name', '--resource-group', required=True, dest='name')
    c.add_argument('-l', '--location')
    cmd(grp, 'list', c_group_list, 'lister les groupes', 'group')
    c = cmd(grp, 'show', c_group_show, 'afficher un groupe', 'group')
    c.add_argument('-n', '--name', '--resource-group', required=True, dest='name')
    c = cmd(grp, 'exists', c_group_exists, 'le groupe existe-t-il ?')
    c.add_argument('-n', '--name', '--resource-group', required=True, dest='name')
    c = cmd(grp, 'delete', c_group_delete, 'supprimer un groupe et TOUTES ses ressources', parents=(sortie, oui,
                                                                                                    attente))
    c.add_argument('-n', '--name', '--resource-group', required=True, dest='name')

    ml = sp.add_parser('ml', help='commandes Machine Learning').add_subparsers()

    w = ml.add_parser('workspace', help='espaces de travail').add_subparsers()
    c = cmd(w, 'create', c_ws_create, 'créer un espace de travail', 'workspace', (sortie, wsp, attente))
    c.add_argument('-n', '--name', required=True)
    c.add_argument('-l', '--location')
    c.add_argument('--display-name')
    cmd(w, 'list', c_ws_list, 'lister les espaces de travail', 'workspace', (sortie, wsp))
    c = cmd(w, 'show', c_ws_show, 'afficher un espace de travail', 'workspace', (sortie, wsp))
    c.add_argument('-n', '--name')
    c = cmd(w, 'delete', c_ws_delete, 'supprimer un espace de travail', None, (sortie, wsp, oui, attente))
    c.add_argument('-n', '--name', required=True)
    c.add_argument('--all-resources', action='store_true')
    c.add_argument('--permanently-delete', action='store_true')

    co = ml.add_parser('compute', help='ressources de calcul').add_subparsers()
    c = cmd(co, 'create', c_compute_create, 'créer un cluster (AmlCompute) ou une instance (ComputeInstance)',
            'compute', (sortie, wsp, attente))
    c.add_argument('-f', '--file')
    c.add_argument('-n', '--name')
    c.add_argument('--type')
    c.add_argument('--size')
    c.add_argument('--min-instances', type=int)
    c.add_argument('--max-instances', type=int)
    c.add_argument('--idle-time-before-scale-down', type=int)
    c.add_argument('--tier')
    cmd(co, 'list', c_compute_list, 'lister', 'compute', (sortie, wsp))
    for n, f, aide in (('show', c_compute_show, 'afficher'), ('start', c_compute_start, 'démarrer une instance'),
                       ('stop', c_compute_stop, 'arrêter une instance'),
                       ('list-nodes', c_compute_nodes, 'lister les nœuds d\'un cluster')):
        c = cmd(co, n, f, aide, 'node' if n == 'list-nodes' else 'compute', (sortie, wsp, attente))
        c.add_argument('-n', '--name', required=True)
    c = cmd(co, 'update', c_compute_update, 'modifier min/max/inactivité d\'un cluster', 'compute', (sortie, wsp))
    c.add_argument('-n', '--name', required=True)
    c.add_argument('--min-instances', type=int)
    c.add_argument('--max-instances', type=int)
    c.add_argument('--idle-time-before-scale-down', type=int)
    c = cmd(co, 'delete', c_compute_delete, 'supprimer', None, (sortie, wsp, oui, attente))
    c.add_argument('-n', '--name', required=True)

    d = ml.add_parser('data', help='données versionnées').add_subparsers()
    c = cmd(d, 'create', c_data_create, 'enregistrer des données (copiées dans le stockage du workspace)', 'data',
            (sortie, wsp))
    c.add_argument('-f', '--file')
    c.add_argument('-n', '--name')
    c.add_argument('-v', '--version')
    c.add_argument('-t', '--type', choices=['uri_file', 'uri_folder', 'mltable'])
    c.add_argument('-p', '--path')
    c.add_argument('-d', '--description')
    c.add_argument('--skip-validation', action='store_true')
    c = cmd(d, 'list', c_data_list, 'lister (dernière version de chaque jeu, ou toutes les versions avec -n)',
            'data', (sortie, wsp))
    c.add_argument('-n', '--name')
    c = cmd(d, 'show', c_data_show, 'afficher', 'data', (sortie, wsp))
    c.add_argument('-n', '--name', required=True)
    c.add_argument('-v', '--version')
    c.add_argument('-l', '--label')

    e = ml.add_parser('environment', help='environnements versionnés').add_subparsers()
    c = cmd(e, 'create', c_env_create, 'créer un environnement depuis un fichier YAML', 'environment', (sortie, wsp))
    c.add_argument('-f', '--file')
    c.add_argument('-n', '--name')
    c.add_argument('-v', '--version')
    cmd(e, 'list', c_env_list, 'lister', 'environment', (sortie, wsp))
    c = cmd(e, 'show', c_env_show, 'afficher', 'environment', (sortie, wsp))
    c.add_argument('-n', '--name', required=True)
    c.add_argument('-v', '--version')
    c.add_argument('-l', '--label')

    j = ml.add_parser('job', help='jobs d\'entraînement').add_subparsers()
    c = cmd(j, 'create', c_job_create, 'soumettre un job décrit en YAML', 'job', (sortie, wsp))
    c.add_argument('-f', '--file', required=True)
    c.add_argument('-n', '--name')
    c.add_argument('-s', '--stream', action='store_true', help='afficher les journaux jusqu\'à la fin du job')
    c.add_argument('--set', action='append', metavar='CLE=VALEUR', help='modifier un champ du YAML, '
                                                                        'ex. inputs.max_depth=8')
    c.add_argument('--web', action='store_true', help=argparse.SUPPRESS)
    c = cmd(j, 'list', c_job_list, 'lister les jobs (du plus récent au plus ancien)', 'job', (sortie, wsp))
    c.add_argument('-r', '--max-results', type=int)
    for n, f, aide in (('show', c_job_show, 'afficher'), ('stream', c_job_stream, 'suivre les journaux'),
                       ('cancel', c_job_cancel, 'annuler')):
        c = cmd(j, n, f, aide, 'job', (sortie, wsp))
        c.add_argument('-n', '--name', required=True)

    m = ml.add_parser('model', help='registre de modèles').add_subparsers()
    c = cmd(m, 'create', c_model_create, 'enregistrer un modèle au registre', 'model', (sortie, wsp))
    c.add_argument('-f', '--file')
    c.add_argument('-n', '--name')
    c.add_argument('-v', '--version')
    c.add_argument('-t', '--type')
    c.add_argument('-p', '--path')
    c.add_argument('-d', '--description')
    c = cmd(m, 'list', c_model_list, 'lister (dernière version, ou toutes les versions avec -n)', 'model',
            (sortie, wsp))
    c.add_argument('-n', '--name')
    c = cmd(m, 'show', c_model_show, 'afficher', 'model', (sortie, wsp))
    c.add_argument('-n', '--name', required=True)
    c.add_argument('-v', '--version')
    c.add_argument('-l', '--label')

    oe = ml.add_parser('online-endpoint', help='points de terminaison en ligne').add_subparsers()
    c = cmd(oe, 'create', c_ep_create, 'créer un point de terminaison', 'endpoint', (sortie, wsp, attente))
    c.add_argument('-f', '--file')
    c.add_argument('-n', '--name')
    c.add_argument('--auth-mode')
    cmd(oe, 'list', c_ep_list, 'lister', 'endpoint', (sortie, wsp))
    c = cmd(oe, 'show', c_ep_show, 'afficher', 'endpoint', (sortie, wsp))
    c.add_argument('-n', '--name', required=True)
    c = cmd(oe, 'update', c_ep_update, 'modifier (répartition du trafic)', 'endpoint', (sortie, wsp, attente))
    c.add_argument('-n', '--name', required=True)
    c.add_argument('-f', '--file')
    c.add_argument('-t', '--traffic', nargs='+', metavar='DEPLOIEMENT=POURCENT')
    c.add_argument('--mirror-traffic', help=argparse.SUPPRESS)
    c = cmd(oe, 'delete', c_ep_delete, 'supprimer (avec tous ses déploiements)', None, (sortie, wsp, oui, attente))
    c.add_argument('-n', '--name', required=True)
    c = cmd(oe, 'invoke', c_ep_invoke, 'appeler le point de terminaison', None, (sortie, wsp))
    c.add_argument('-n', '--name', required=True)
    c.add_argument('-r', '--request-file', required=True)
    c.add_argument('-d', '--deployment-name')
    c = cmd(oe, 'get-credentials', c_ep_cles, 'afficher les clés', None, (sortie, wsp))
    c.add_argument('-n', '--name', required=True)
    c = cmd(oe, 'regenerate-keys', c_ep_regen, 'régénérer une clé', None, (sortie, wsp))
    c.add_argument('-n', '--name', required=True)
    c.add_argument('--key-type', choices=['primary', 'secondary'], default='primary')

    od = ml.add_parser('online-deployment', help='déploiements en ligne').add_subparsers()
    c = cmd(od, 'create', c_dep_create, 'créer un déploiement', 'deployment', (sortie, wsp, attente))
    c.add_argument('-f', '--file', required=True)
    c.add_argument('-n', '--name')
    c.add_argument('-e', '--endpoint-name')
    c.add_argument('--all-traffic', action='store_true', help='lui donner 100 %% du trafic une fois prêt')
    c.add_argument('--skip-script-validation', action='store_true', help=argparse.SUPPRESS)
    c = cmd(od, 'list', c_dep_list, 'lister', 'deployment', (sortie, wsp))
    c.add_argument('-e', '--endpoint-name', required=True)
    c = cmd(od, 'show', c_dep_show, 'afficher', 'deployment', (sortie, wsp))
    c.add_argument('-n', '--name', required=True)
    c.add_argument('-e', '--endpoint-name', required=True)
    c = cmd(od, 'delete', c_dep_delete, 'supprimer', None, (sortie, wsp, oui, attente))
    c.add_argument('-n', '--name', required=True)
    c.add_argument('-e', '--endpoint-name', required=True)
    c = cmd(od, 'get-logs', c_dep_logs, 'journaux du serveur d\'inférence', None, (sortie, wsp))
    c.add_argument('-n', '--name', required=True)
    c.add_argument('-e', '--endpoint-name', required=True)
    c.add_argument('-l', '--lines', type=int, default=100)
    c.add_argument('--container-type', help=argparse.SUPPRESS)
    return p


def main(argv=None):
    if os.environ.get('PYTHONIOENCODING') is None:
        try:
            sys.stdout.reconfigure(encoding='utf-8')
            sys.stderr.reconfigure(encoding='utf-8')
        except (AttributeError, ValueError):
            pass
    p = construire()
    a = p.parse_args(argv)
    if not hasattr(a, 'action'):
        p.print_help()
        return 0
    try:
        res = a.action(a)
        if a.action in (c_start, c_diagnostic):
            return res or 0
        afficher(res, a, a.genre)
    except ErreurCli as e:
        print('ERROR: %s' % e, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == '__main__':
    sys.exit(main())
