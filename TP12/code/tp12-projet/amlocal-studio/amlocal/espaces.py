"""Groupes de ressources, espaces de travail (avec leur serveur MLflow), données, environnements, modèles."""
import datetime as dt
import getpass
import os
import shutil
import sys
import threading
import time
import uuid
from pathlib import Path

import yaml

from . import config, couts, processus, store
from .schemas import ErreurPlateforme, ref_asset, valider, verifier_nom

PROCS_MLFLOW = {}          # id du workspace -> Popen du serveur MLflow
VERROU_MLFLOW = threading.RLock()   # l'API « fluent » de MLflow utilise un état global


def iso(t):
    return dt.datetime.fromtimestamp(t, tz=dt.timezone.utc).isoformat() if t else None


def abonnement():
    sub = store.meta('abonnement')
    if not sub:
        sub = {'id': str(uuid.uuid4()), 'tenant': str(uuid.uuid4())}
        store.set_meta('abonnement', sub)
    return sub


def compte():
    sub = abonnement()
    try:
        utilisateur = getpass.getuser()
    except Exception:
        utilisateur = 'etudiant'
    return {'cloudName': 'Local', 'id': sub['id'], 'isDefault': True, 'name': 'Abonnement local (gratuit)',
            'state': 'Enabled', 'tenantId': sub['tenant'], 'homeTenantId': sub['tenant'],
            'user': {'name': utilisateur + '@local', 'type': 'user'},
            'credit_simule_restant_usd': round(couts.credit_restant(), 2)}


def _id(*morceaux):
    return '/subscriptions/%s/' % abonnement()['id'] + '/'.join(morceaux)


def tri_version(v):
    try:
        return (0, int(v), '')
    except (TypeError, ValueError):
        return (1, 0, str(v))


# ------------------------------------------------------------------ groupes de ressources
def groupe(nom):
    g = store.un('SELECT * FROM groupes WHERE nom=?', (nom,))
    if not g:
        raise ErreurPlateforme("Le groupe de ressources « %s » est introuvable. Groupes existants : %s"
                               % (nom, ', '.join(x['nom'] for x in groupes()) or 'aucun'), 404)
    return g


def groupes():
    return store.tous('SELECT * FROM groupes ORDER BY cree')


def vue_groupe(g):
    return {'id': _id('resourceGroups', g['nom']), 'location': g['region'], 'managedBy': None, 'name': g['nom'],
            'properties': {'provisioningState': g['etat']}, 'tags': None, 'type': 'resourceGroups'}


def creer_groupe(nom, region):
    verifier_nom(nom, 'groupe')
    region = (region or 'westeurope').lower()
    if region not in config.REGIONS:
        raise ErreurPlateforme("Région inconnue « %s ». Régions disponibles : %s" % (region, ', '.join(config.REGIONS)))
    g = store.un('SELECT * FROM groupes WHERE nom=?', (nom,))
    if g:
        if g['etat'] == 'Deleting':
            raise ErreurPlateforme("Le groupe « %s » est en cours de suppression : réessayez dans un instant." % nom,
                                   409)
        return g
    store.ex('INSERT INTO groupes (nom, region, cree, etat) VALUES (?,?,?,?)', (nom, region, time.time(),
                                                                                'Succeeded'))
    return groupe(nom)


def supprimer_groupe(nom, attendre=True):
    g = groupe(nom)
    store.maj('groupes', {'nom': nom}, etat='Deleting')

    def travail():
        for ws in store.tous('SELECT * FROM workspaces WHERE groupe=?', (nom,)):
            supprimer_workspace(ws)
        time.sleep(1.5)
        shutil.rmtree(config.HOME / 'workspaces' / nom, ignore_errors=True)
        store.ex('DELETE FROM groupes WHERE nom=?', (nom,))

    if attendre:
        travail()
        return None
    threading.Thread(target=travail, daemon=True).start()
    return vue_groupe(dict(g, etat='Deleting'))


# ------------------------------------------------------------------ espaces de travail
def workspace(groupe_nom, nom):
    if not nom:
        raise ErreurPlateforme("Précisez l'espace de travail (-w) ou définissez une valeur par défaut : "
                               "amlocal configure --defaults workspace=NOM group=GROUPE")
    if not groupe_nom:
        raise ErreurPlateforme("Précisez le groupe de ressources (-g) ou définissez une valeur par défaut : "
                               "amlocal configure --defaults workspace=NOM group=GROUPE")
    groupe(groupe_nom)
    ws = store.un('SELECT * FROM workspaces WHERE groupe=? AND nom=?', (groupe_nom, nom))
    if not ws:
        raise ErreurPlateforme("L'espace de travail « %s » est introuvable dans le groupe « %s »." % (nom, groupe_nom),
                               404)
    if ws['etat'] == 'Creating':
        raise ErreurPlateforme("L'espace de travail « %s » est en cours de création : patientez." % nom, 409)
    return ws


def workspaces(groupe_nom=None):
    if groupe_nom:
        return store.tous('SELECT * FROM workspaces WHERE groupe=? ORDER BY cree', (groupe_nom,))
    return store.tous('SELECT * FROM workspaces ORDER BY cree')


def vue_workspace(ws):
    return {'id': _id('resourceGroups', ws['groupe'], 'workspaces', ws['nom']), 'name': ws['nom'],
            'display_name': ws['nom'], 'location': ws['region'], 'resource_group': ws['groupe'],
            'provisioning_state': ws['etat'], 'mlflow_tracking_uri': uri_mlflow(ws),
            'studio_url': '%s/ws/%s/%s/' % (config.URL, ws['groupe'], ws['nom']),
            'storage_account': 'local:' + str(ws['dossier'] or ''),
            'creation_context': {'created_at': iso(ws['cree'])}}


def creer_workspace(nom, groupe_nom, region=None, attendre=True):
    verifier_nom(nom, 'workspace')
    g = groupe(groupe_nom)
    if g['etat'] == 'Deleting':
        raise ErreurPlateforme("Le groupe « %s » est en cours de suppression." % groupe_nom, 409)
    ws = store.un('SELECT * FROM workspaces WHERE groupe=? AND nom=?', (groupe_nom, nom))
    if ws:
        return ws
    dossier = config.HOME / 'workspaces' / groupe_nom / nom
    store.ex('INSERT INTO workspaces (nom, groupe, region, cree, etat, dossier) VALUES (?,?,?,?,?,?)',
             (nom, groupe_nom, region or g['region'], time.time(), 'Creating', str(dossier)))
    ws = store.un('SELECT * FROM workspaces WHERE groupe=? AND nom=?', (groupe_nom, nom))

    def travail():
        try:
            time.sleep(config.DELAI_WORKSPACE)
            dossier.mkdir(parents=True, exist_ok=True)
            pris = [w['port_mlflow'] for w in workspaces() if w['port_mlflow']]
            port = processus.port_libre(config.PORT_MLFLOW_MIN, pris)
            store.maj('workspaces', {'id': ws['id']}, port_mlflow=port)
            demarrer_mlflow(store.un('SELECT * FROM workspaces WHERE id=?', (ws['id'],)))
            cid = couts.ouvrir(groupe_nom, nom, nom, 'workspace', '-', config.PRIX_WORKSPACE)
            store.maj('workspaces', {'id': ws['id']}, etat='Succeeded', cout_id=cid)
        except Exception as e:  # noqa
            store.maj('workspaces', {'id': ws['id']}, etat='Failed')
            print('[plateforme] échec de création du workspace :', e, file=sys.stderr)

    if attendre:
        travail()
    else:
        threading.Thread(target=travail, daemon=True).start()
    return store.un('SELECT * FROM workspaces WHERE id=?', (ws['id'],))


def supprimer_workspace(ws):
    from . import calcul, service
    store.maj('workspaces', {'id': ws['id']}, etat='Deleting')
    service.supprimer_tout(ws)
    calcul.supprimer_tout(ws)
    arreter_mlflow(ws['id'])
    couts.fermer(ws['cout_id'])
    for table in ('calculs', 'noeuds', 'donnees', 'environnements', 'jobs', 'endpoints', 'deploiements', 'requetes'):
        store.ex('DELETE FROM %s WHERE ws=?' % table, (ws['id'],))
    store.ex('DELETE FROM workspaces WHERE id=?', (ws['id'],))
    if ws['dossier']:
        shutil.rmtree(ws['dossier'], ignore_errors=True)


# ------------------------------------------------------------------ serveur MLflow du workspace
def uri_mlflow(ws):
    return 'http://127.0.0.1:%s' % ws['port_mlflow'] if ws.get('port_mlflow') else None


def env_mlflow():
    env = dict(os.environ)
    # « mlflow models serve » lance uvicorn par son nom : on place d'abord le dossier de notre Python,
    # sinon un autre uvicorn du PATH (Anaconda, autre venv…) est pris et le déploiement échoue.
    env['PATH'] = os.path.dirname(sys.executable) + os.pathsep + env.get('PATH', '')
    env.update({'MLFLOW_DISABLE_AGENT_HINT': '1', 'MLFLOW_SERVER_ENABLE_JOB_EXECUTION': 'false',
                'PYTHONUNBUFFERED': '1', 'PYTHONIOENCODING': 'utf-8'})
    return env


def demarrer_mlflow(ws, attendre=True):
    p = PROCS_MLFLOW.get(ws['id'])
    url = uri_mlflow(ws)
    if p and p.poll() is None and processus.repond(url + '/health'):
        return
    if processus.repond(url + '/health'):   # déjà lancé (par exemple par une session précédente)
        return
    dossier = Path(ws['dossier'])
    dossier.mkdir(parents=True, exist_ok=True)
    (dossier / 'artefacts').mkdir(exist_ok=True)
    cmd = [sys.executable, '-m', 'mlflow', 'server',
           '--backend-store-uri', 'sqlite:///' + (dossier / 'mlflow.db').as_posix(),
           '--artifacts-destination', (dossier / 'artefacts').as_uri(),
           '--host', '127.0.0.1', '--port', str(ws['port_mlflow']), '--workers', '1',
           '--allowed-hosts', 'localhost,localhost:*,127.0.0.1,127.0.0.1:*,host.docker.internal,'
                              'host.docker.internal:*']
    PROCS_MLFLOW[ws['id']] = processus.lancer(cmd, str(dossier / 'mlflow-serveur.log'), env=env_mlflow(),
                                              cwd=str(dossier))
    if attendre and not processus.attendre(url + '/health', 90, PROCS_MLFLOW[ws['id']].pid):
        lignes = processus.fin_du_fichier(str(dossier / 'mlflow-serveur.log'), 15)
        raise ErreurPlateforme("Le serveur MLflow de l'espace de travail n'a pas démarré :\n" + '\n'.join(lignes),
                               500)


def arreter_mlflow(ws_id):
    p = PROCS_MLFLOW.pop(ws_id, None)
    if p:
        processus.tuer(p.pid)


def client(ws):
    from mlflow import MlflowClient
    url = uri_mlflow(ws)
    if not processus.repond(url + '/health'):
        demarrer_mlflow(ws)
    return MlflowClient(tracking_uri=url, registry_uri=url)


# ------------------------------------------------------------------ données
def _version_suivante(table, ws, nom):
    vs = [r['version'] for r in store.tous('SELECT version FROM %s WHERE ws=? AND nom=?' % table, (ws['id'], nom))]
    nums = [int(v) for v in vs if str(v).isdigit()]
    return str(max(nums) + 1 if nums else 1)


def creer_donnees(ws, nom, version, type_, chemin, description=None):
    verifier_nom(nom, 'asset')
    type_ = (type_ or 'uri_folder').lower()
    if type_ not in ('uri_file', 'uri_folder', 'mltable'):
        raise ErreurPlateforme("Type de données inconnu « %s » : uri_file, uri_folder ou mltable." % type_)
    source = Path(chemin)
    if not source.exists():
        raise ErreurPlateforme("Chemin introuvable : %s" % chemin, 404)
    if type_ == 'uri_file' and not source.is_file():
        raise ErreurPlateforme("uri_file attend un fichier, « %s » est un dossier : utilisez uri_folder." % chemin)
    if type_ != 'uri_file' and not source.is_dir():
        raise ErreurPlateforme("%s attend un dossier, « %s » est un fichier : utilisez uri_file." % (type_, chemin))
    version = str(version) if version not in (None, '') else _version_suivante('donnees', ws, nom)
    if store.un('SELECT 1 FROM donnees WHERE ws=? AND nom=? AND version=?', (ws['id'], nom, version)):
        raise ErreurPlateforme("Les données %s:%s existent déjà. Une version est immuable : créez la version "
                               "suivante (-v %s)." % (nom, version, _version_suivante('donnees', ws, nom)), 409)
    dest = Path(ws['dossier']) / 'datastore' / nom / version
    dest.mkdir(parents=True, exist_ok=True)
    if type_ == 'uri_file':
        cible = dest / source.name
        shutil.copy2(source, cible)
    else:
        cible = dest / source.name
        shutil.copytree(source, cible, dirs_exist_ok=True)
    store.ex('INSERT INTO donnees (ws, nom, version, type, chemin, source, description, cree) VALUES (?,?,?,?,?,?,?,?)',
             (ws['id'], nom, version, type_, str(cible), str(source.resolve()), description, time.time()))
    return donnee(ws, nom, version)


def donnee(ws, nom, version=None):
    if version in (None, '', 'latest'):
        vs = store.tous('SELECT * FROM donnees WHERE ws=? AND nom=?', (ws['id'], nom))
        if not vs:
            raise ErreurPlateforme("Données « %s » introuvables dans l'espace de travail." % nom, 404)
        return max(vs, key=lambda d: tri_version(d['version']))
    d = store.un('SELECT * FROM donnees WHERE ws=? AND nom=? AND version=?', (ws['id'], nom, str(version)))
    if not d:
        raise ErreurPlateforme("Données %s:%s introuvables. Versions existantes : %s" % (
            nom, version, ', '.join(x['version'] for x in store.tous(
                'SELECT version FROM donnees WHERE ws=? AND nom=?', (ws['id'], nom))) or 'aucune'), 404)
    return d


def donnees(ws, nom=None):
    if nom:
        return sorted(store.tous('SELECT * FROM donnees WHERE ws=? AND nom=?', (ws['id'], nom)),
                      key=lambda d: tri_version(d['version']))
    res = {}
    for d in store.tous('SELECT * FROM donnees WHERE ws=?', (ws['id'],)):
        if d['nom'] not in res or tri_version(d['version']) > tri_version(res[d['nom']]['version']):
            res[d['nom']] = d
    return sorted(res.values(), key=lambda d: d['nom'])


def vue_donnee(ws, d):
    return {'id': _id('resourceGroups', ws['groupe'], 'workspaces', ws['nom'], 'data', d['nom'], 'versions',
                      d['version']),
            'name': d['nom'], 'version': d['version'], 'type': d['type'], 'path': 'azureml://datastores/'
            'workspaceblobstore/paths/%s/%s/%s' % (d['nom'], d['version'], Path(d['chemin']).name),
            'local_path': d['chemin'], 'description': d['description'],
            'creation_context': {'created_at': iso(d['cree'])}, 'latest_version': d['version']}


# ------------------------------------------------------------------ environnements
def creer_environnement(ws, doc, dossier_base, fichier='env.yml', version=None):
    valider(doc, 'environment', fichier)
    nom = doc['name']
    verifier_nom(nom, 'asset')
    if not doc.get('image') and not doc.get('build'):
        raise ErreurPlateforme("La validation de %s a échoué :\n  - image : une image de base (image) ou un "
                               "contexte de construction (build) est obligatoire" % fichier)
    conda = None
    cf = doc.get('conda_file')
    if isinstance(cf, dict):
        conda = yaml.safe_dump(cf, allow_unicode=True, sort_keys=False)
    elif cf:
        p = Path(dossier_base) / cf
        if not p.is_file():
            raise ErreurPlateforme("Fichier conda introuvable : %s (chemin relatif à %s)" % (cf, fichier), 404)
        conda = p.read_text(encoding='utf-8')
        try:
            yaml.safe_load(conda)
        except yaml.YAMLError as e:
            raise ErreurPlateforme("Le fichier %s n'est pas un YAML valide : %s" % (cf, e))
    build = doc.get('build')
    if build:
        bp = Path(dossier_base) / build.get('path', '.')
        if not (bp / build.get('dockerfile_path', 'Dockerfile')).is_file():
            raise ErreurPlateforme("Dockerfile introuvable dans %s" % bp, 404)
        build = dict(build, path=str(bp.resolve()))
    version = str(version or doc.get('version') or _version_suivante('environnements', ws, nom))
    if store.un('SELECT 1 FROM environnements WHERE ws=? AND nom=? AND version=?', (ws['id'], nom, version)):
        existant = environnement(ws, nom, version)
        if (existant['conda'] or '') == (conda or '') and existant['image'] == (doc.get('image') or ''):
            return existant   # même contenu : la plateforme renvoie la version existante
        raise ErreurPlateforme("L'environnement %s:%s existe déjà avec un contenu différent. Une version est "
                               "immuable : créez la version %s." % (nom, version,
                                                                    _version_suivante('environnements', ws, nom)), 409)
    image = doc.get('image') or ''
    if build:
        image = 'build:' + store.jd(build)
    store.ex('INSERT INTO environnements (ws, nom, version, image, conda, description, cree) VALUES (?,?,?,?,?,?,?)',
             (ws['id'], nom, version, image, conda, doc.get('description'), time.time()))
    return environnement(ws, nom, version)


def environnement(ws, nom, version=None):
    if version in (None, '', 'latest'):
        vs = store.tous('SELECT * FROM environnements WHERE ws=? AND nom=?', (ws['id'], nom))
        if not vs:
            raise ErreurPlateforme("Environnement « %s » introuvable. Créez-le : amlocal ml environment create "
                                   "-f env.yml" % nom, 404)
        return max(vs, key=lambda d: tri_version(d['version']))
    e = store.un('SELECT * FROM environnements WHERE ws=? AND nom=? AND version=?', (ws['id'], nom, str(version)))
    if not e:
        raise ErreurPlateforme("Environnement %s:%s introuvable." % (nom, version), 404)
    return e


def environnements(ws):
    res = {}
    for d in store.tous('SELECT * FROM environnements WHERE ws=?', (ws['id'],)):
        if d['nom'] not in res or tri_version(d['version']) > tri_version(res[d['nom']]['version']):
            res[d['nom']] = d
    return sorted(res.values(), key=lambda d: d['nom'])


def vue_environnement(ws, e):
    v = {'id': _id('resourceGroups', ws['groupe'], 'workspaces', ws['nom'], 'environments', e['nom'], 'versions',
                   e['version']),
         'name': e['nom'], 'version': e['version'], 'description': e['description'],
         'conda_file': yaml.safe_load(e['conda']) if e['conda'] else None,
         'creation_context': {'created_at': iso(e['cree'])}, 'os_type': 'linux', 'latest_version': e['version']}
    if e['image'].startswith('build:'):
        v['build'] = store.jl(e['image'][6:])
    else:
        v['image'] = e['image']
    return v


# ------------------------------------------------------------------ modèles (registre MLflow du workspace)
def _job_vers_run(ws, nom_job):
    j = store.un('SELECT * FROM jobs WHERE ws=? AND nom=?', (ws['id'], nom_job))
    if not j:
        raise ErreurPlateforme("Job « %s » introuvable. Liste des jobs : amlocal ml job list -o table" % nom_job, 404)
    if j['statut'] != 'Completed':
        raise ErreurPlateforme("Le job %s n'est pas terminé avec succès (statut : %s)." % (nom_job, j['statut']), 409)
    if not j['run_id']:
        raise ErreurPlateforme("Le job %s n'a pas de run MLflow associé." % nom_job, 409)
    return j['run_id']


def _analyser_chemin(ws, chemin):
    """Renvoie (run_id, sous_chemin) ou (None, dossier_local)."""
    c = str(chemin).strip()
    if c.startswith('azureml://jobs/'):
        reste = c[len('azureml://jobs/'):].strip('/')
        morceaux = reste.split('/')
        nom_job = morceaux[0]
        suite = morceaux[1:]
        if suite[:2] == ['outputs', 'artifacts']:
            suite = suite[2:]
            if suite[:1] == ['paths']:
                suite = suite[1:]
        elif suite[:1] == ['outputs']:
            suite = ['outputs'] + suite[1:]
        if not suite:
            raise ErreurPlateforme("Chemin incomplet : précisez le dossier du modèle, par exemple "
                                   "azureml://jobs/%s/outputs/artifacts/model" % nom_job)
        return _job_vers_run(ws, nom_job), '/'.join(suite), nom_job
    if c.startswith('runs:/'):
        reste = c[len('runs:/'):].strip('/')
        rid, _, sous = reste.partition('/')
        return rid, sous or 'model', None
    p = Path(c)
    if p.is_dir() and (p / 'MLmodel').is_file():
        return None, str(p.resolve()), None
    raise ErreurPlateforme("Chemin de modèle non reconnu : %s\nFormes acceptées : azureml://jobs/NOM_DU_JOB/outputs/"
                           "artifacts/model, runs:/RUN_ID/model, ou un dossier local contenant un fichier MLmodel."
                           % chemin)


def creer_modele(ws, nom, chemin, type_='mlflow_model', version=None, description=None):
    verifier_nom(nom, 'asset')
    if (type_ or 'mlflow_model') != 'mlflow_model':
        raise ErreurPlateforme("Seuls les modèles de type mlflow_model sont pris en charge par cette plateforme "
                               "(déploiement sans code, comme au TP 12).")
    c = client(ws)
    run_id, sous, nom_job = _analyser_chemin(ws, chemin)
    model_id = None
    with VERROU_MLFLOW:
        import mlflow
        mlflow.set_tracking_uri(uri_mlflow(ws))
        mlflow.set_registry_uri(uri_mlflow(ws))
        if run_id is None:   # dossier local : on le dépose dans un run d'enregistrement
            exp = c.get_experiment_by_name('enregistrements-manuels')
            eid = exp.experiment_id if exp else c.create_experiment('enregistrements-manuels')
            r = c.create_run(eid, run_name='enregistrement-' + nom)
            c.log_artifacts(r.info.run_id, sous, 'model')
            c.set_terminated(r.info.run_id)
            run_id, sous = r.info.run_id, 'model'
            source = 'runs:/%s/model' % run_id
        else:
            try:
                run = c.get_run(run_id)
            except Exception:
                raise ErreurPlateforme("Run MLflow %s introuvable." % run_id, 404)
            nom_modele = sous.split('/')[-1]
            trouves = []
            try:
                trouves = c.search_logged_models(experiment_ids=[run.info.experiment_id],
                                                 filter_string="source_run_id='%s'" % run_id)
            except Exception:
                pass
            candidats = [m for m in trouves if m.name == nom_modele]
            if candidats:
                m = max(candidats, key=lambda m: m.creation_timestamp or 0)
                model_id = m.model_id
                source = 'models:/%s' % model_id
            else:
                arts = [a.path for a in c.list_artifacts(run_id, sous)] if sous else []
                if not any(a.endswith('MLmodel') for a in arts):
                    noms = sorted({m.name for m in trouves})
                    raise ErreurPlateforme("Aucun modèle MLflow « %s » dans le job %s. Modèles journalisés par ce "
                                           "job : %s" % (nom_modele, nom_job or run_id, ', '.join(noms) or 'aucun'),
                                           404)
                source = 'runs:/%s/%s' % (run_id, sous)
        try:
            c.create_registered_model(nom)
        except Exception:
            pass
        kw = {'model_id': model_id} if model_id else {}
        try:
            mv = c.create_model_version(nom, source, run_id=run_id, description=description, **kw)
        except TypeError:
            mv = c.create_model_version(nom, source, run_id=run_id, description=description)
        for _ in range(60):
            mv = c.get_model_version(nom, mv.version)
            if mv.status == 'READY':
                break
            time.sleep(0.5)
        if nom_job:
            c.set_model_version_tag(nom, mv.version, 'job', nom_job)
    res = vue_modele(ws, mv)
    if version and str(version) != str(mv.version):
        res['avertissement'] = ("Version %s demandée, mais le registre attribue les versions dans l'ordre : "
                                "version %s créée." % (version, mv.version))
    return res


def vue_modele(ws, mv):
    return {'id': _id('resourceGroups', ws['groupe'], 'workspaces', ws['nom'], 'models', mv.name, 'versions',
                      str(mv.version)),
            'name': mv.name, 'version': str(mv.version), 'type': 'mlflow_model', 'description': mv.description,
            'path': mv.source, 'job_name': (mv.tags or {}).get('job'), 'run_id': mv.run_id,
            'stage': 'Development', 'tags': dict(mv.tags or {}),
            'creation_context': {'created_at': iso((mv.creation_timestamp or 0) / 1000)}}


def modeles(ws):
    c = client(ws)
    res = []
    for rm in c.search_registered_models():
        vs = c.search_model_versions("name='%s'" % rm.name)
        if vs:
            res.append(max(vs, key=lambda v: int(v.version)))
    return [vue_modele(ws, v) for v in sorted(res, key=lambda v: v.name)]


def versions_modele(ws, nom):
    c = client(ws)
    vs = c.search_model_versions("name='%s'" % nom)
    if not vs:
        raise ErreurPlateforme("Modèle « %s » introuvable dans le registre." % nom, 404)
    return [vue_modele(ws, v) for v in sorted(vs, key=lambda v: int(v.version))]


def modele(ws, nom, version=None):
    c = client(ws)
    if version in (None, '', 'latest'):
        vs = c.search_model_versions("name='%s'" % nom)
        if not vs:
            raise ErreurPlateforme("Modèle « %s » introuvable dans le registre. Modèles : %s" % (
                nom, ', '.join(m['name'] for m in modeles(ws)) or 'aucun'), 404)
        return max(vs, key=lambda v: int(v.version))
    try:
        return c.get_model_version(nom, str(version))
    except Exception:
        raise ErreurPlateforme("Modèle %s:%s introuvable dans le registre." % (nom, version), 404)


def resoudre_modele(ws, ref):
    if isinstance(ref, dict):
        raise ErreurPlateforme("Modèle décrit en ligne non pris en charge : enregistrez-le puis utilisez "
                               "azureml:NOM:VERSION.")
    nom, version = ref_asset(ref)
    return modele(ws, nom, version)
