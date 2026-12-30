"""Points de terminaison en ligne : déploiements (processus ou Docker), clés, répartition du trafic, appels."""
import json
import random
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import yaml

from . import calcul, config, couts, espaces, processus, store
from .schemas import ErreurPlateforme, valider, verifier_nom

def _dumps(o):
    return json.dumps(o, ensure_ascii=False)


INSTANCES = {}      # (ws, endpoint, deploiement) -> [{'port', 'pid', 'conteneur'}]
TOUR = {}           # répartition circulaire entre les instances


def _cle():
    return secrets.token_urlsafe(24)


def endpoint(ws, nom):
    e = store.un('SELECT * FROM endpoints WHERE ws=? AND nom=?', (ws['id'], nom))
    if not e:
        raise ErreurPlateforme("Point de terminaison « %s » introuvable dans l'espace de travail. Créez-le : "
                               "amlocal ml online-endpoint create -f endpoint.yml" % nom, 404)
    return e


def endpoints(ws):
    return store.tous('SELECT * FROM endpoints WHERE ws=? ORDER BY cree', (ws['id'],))


def uri_score(nom):
    return '%s/endpoints/%s/score' % (config.URL, nom)


def vue_endpoint(ws, e):
    return {'id': espaces._id('resourceGroups', ws['groupe'], 'workspaces', ws['nom'], 'onlineEndpoints', e['nom']),
            'name': e['nom'], 'auth_mode': e['auth'], 'kind': 'Managed', 'location': ws['region'],
            'provisioning_state': e['etat'], 'scoring_uri': uri_score(e['nom']),
            'openapi_uri': None, 'traffic': store.jl(e['trafic'], {}), 'mirror_traffic': {},
            'public_network_access': 'enabled', 'description': e['description'],
            'deployments': [d['nom'] for d in deploiements(ws, e['nom'])],
            'creation_context': {'created_at': espaces.iso(e['cree'])}}


def creer_endpoint(ws, doc, fichier='endpoint.yml'):
    valider(doc, 'endpoint', fichier)
    nom = str(doc['name'])
    verifier_nom(nom, 'endpoint')
    auth = str(doc.get('auth_mode', 'key')).lower()
    if auth not in ('key', 'aml_token', 'aad_token'):
        raise ErreurPlateforme("auth_mode doit valoir key, aml_token ou aad_token (reçu %r)." % auth)
    if store.un('SELECT 1 FROM endpoints WHERE nom=?', (nom,)):
        raise ErreurPlateforme("Le nom de point de terminaison « %s » est déjà pris dans la région : il doit être "
                               "unique. Ajoutez vos initiales." % nom, 409)
    store.ex('INSERT INTO endpoints (ws, nom, auth, cle1, cle2, trafic, etat, description, cree) '
             'VALUES (?,?,?,?,?,?,?,?,?)', (ws['id'], nom, auth, _cle(), _cle(), '{}', 'Creating',
                                            doc.get('description'), time.time()))

    def fini():
        time.sleep(2)
        store.maj('endpoints', {'ws': ws['id'], 'nom': nom}, etat='Succeeded')
    threading.Thread(target=fini, daemon=True).start()
    return endpoint(ws, nom)


def cles(ws, nom):
    e = endpoint(ws, nom)
    return {'primaryKey': e['cle1'], 'secondaryKey': e['cle2']}


def regenerer_cle(ws, nom, type_cle):
    endpoint(ws, nom)
    champ = 'cle1' if type_cle.lower() == 'primary' else 'cle2'
    store.maj('endpoints', {'ws': ws['id'], 'nom': nom}, **{champ: _cle()})
    return cles(ws, nom)


def lire_trafic(texte):
    if isinstance(texte, dict):
        paires = texte.items()
    else:
        paires = []
        for morceau in re.split(r'[\s,]+', str(texte).strip()):
            if not morceau:
                continue
            if '=' not in morceau:
                raise ErreurPlateforme("Trafic illisible « %s » : écrivez par exemple 'bleu=90 vert=10'." % morceau)
            k, v = morceau.split('=', 1)
            paires.append((k, v))
    res = {}
    for k, v in paires:
        try:
            v = int(v)
        except (TypeError, ValueError):
            raise ErreurPlateforme("Pourcentage de trafic invalide pour %s : %r (entier de 0 à 100)." % (k, v))
        if not 0 <= v <= 100:
            raise ErreurPlateforme("Pourcentage de trafic hors bornes pour %s : %d." % (k, v))
        res[k] = v
    return res


def maj_trafic(ws, nom, texte):
    e = endpoint(ws, nom)
    nouveau = lire_trafic(texte)
    deps = {d['nom']: d for d in deploiements(ws, nom)}
    for k in nouveau:
        if k not in deps:
            raise ErreurPlateforme("Le déploiement « %s » n'existe pas sur %s. Déploiements : %s" % (
                k, nom, ', '.join(deps) or 'aucun'), 404)
        if nouveau[k] > 0 and deps[k]['etat'] != 'Succeeded':
            raise ErreurPlateforme("Le déploiement « %s » n'est pas prêt (état %s) : impossible de lui envoyer du "
                                   "trafic." % (k, deps[k]['etat']), 409)
    trafic = store.jl(e['trafic'], {})
    trafic.update(nouveau)
    trafic = {k: v for k, v in trafic.items() if k in deps}
    total = sum(trafic.values())
    if total not in (0, 100):
        raise ErreurPlateforme("La somme des pourcentages de trafic doit valoir 100 (ou 0) ; elle vaut %d : %s"
                               % (total, ', '.join('%s=%d' % kv for kv in trafic.items())))
    store.maj('endpoints', {'ws': ws['id'], 'nom': nom}, trafic=store.jd(trafic))
    return endpoint(ws, nom)


def supprimer_endpoint(ws, nom):
    endpoint(ws, nom)
    store.maj('endpoints', {'ws': ws['id'], 'nom': nom}, etat='Deleting')
    for d in deploiements(ws, nom):
        _supprimer_deploiement(ws, d)
    store.ex('DELETE FROM endpoints WHERE ws=? AND nom=?', (ws['id'], nom))
    store.ex('DELETE FROM requetes WHERE ws=? AND endpoint=?', (ws['id'], nom))
    shutil.rmtree(Path(ws['dossier']) / 'endpoints' / nom, ignore_errors=True)


def supprimer_tout(ws):
    for e in endpoints(ws):
        supprimer_endpoint(ws, e['nom'])


# ------------------------------------------------------------------ déploiements
def deploiement(ws, ep, nom):
    d = store.un('SELECT * FROM deploiements WHERE ws=? AND endpoint=? AND nom=?', (ws['id'], ep, nom))
    if not d:
        raise ErreurPlateforme("Déploiement « %s » introuvable sur %s." % (nom, ep), 404)
    return d


def deploiements(ws, ep):
    return store.tous('SELECT * FROM deploiements WHERE ws=? AND endpoint=? ORDER BY cree', (ws['id'], ep))


def dossier_dep(ws, ep, nom):
    return Path(ws['dossier']) / 'endpoints' / ep / nom


def vue_deploiement(ws, d):
    return {'id': espaces._id('resourceGroups', ws['groupe'], 'workspaces', ws['nom'], 'onlineEndpoints',
                              d['endpoint'], 'deployments', d['nom']),
            'name': d['nom'], 'endpoint_name': d['endpoint'], 'model': d['modele'], 'instance_type': d['taille'],
            'instance_count': d['instances'], 'provisioning_state': d['etat'], 'type': 'managed',
            'execution': d['execution'], 'error': d['erreur'],
            'prix_simule_usd_par_heure': round(config.prix(d['taille']) * d['instances'], 4),
            'creation_context': {'created_at': espaces.iso(d['cree'])}}


def _journal(ws, ep, nom, texte):
    d = dossier_dep(ws, ep, nom)
    d.mkdir(parents=True, exist_ok=True)
    with open(d / 'plateforme.log', 'a', encoding='utf-8') as f:
        f.write(time.strftime('%Y-%m-%d %H:%M:%S ') + texte.rstrip() + '\n')


def creer_deploiement(ws, doc, tout_le_trafic=False, fichier='deployment.yml'):
    valider(doc, 'deployment', fichier)
    nom, ep = str(doc['name']), str(doc['endpoint_name'])
    verifier_nom(nom, 'deployment')
    e = endpoint(ws, ep)
    if doc.get('code_configuration') or doc.get('environment'):
        raise ErreurPlateforme("Déploiement avec script de score (code_configuration / environment) non pris en "
                               "charge ici : utilisez un modèle MLflow enregistré (déploiement sans code), comme "
                               "au TP 12.")
    if store.un('SELECT 1 FROM deploiements WHERE ws=? AND endpoint=? AND nom=?', (ws['id'], ep, nom)):
        raise ErreurPlateforme("Le déploiement « %s » existe déjà sur %s. Pour le remplacer : supprimez-le "
                               "(amlocal ml online-deployment delete) puis recréez-le." % (nom, ep), 409)
    mv = espaces.resoudre_modele(ws, doc['model'])
    taille = str(doc.get('instance_type') or 'Standard_DS3_v2')
    if taille not in config.PRIX:
        raise ErreurPlateforme("instance_type inconnu « %s ». Tailles : %s" % (taille, ', '.join(config.PRIX)))
    n = int(doc.get('instance_count', 1))
    if not 1 <= n <= 4:
        raise ErreurPlateforme("instance_count doit être compris entre 1 et 4 sur cette plateforme (reçu %d)." % n)
    runtime = calcul.execution_courante()
    if runtime == 'docker':
        ok, msg = processus.docker_disponible()
        if not ok:
            raise ErreurPlateforme('Exécution Docker impossible : %s.' % msg)
    ref = 'azureml:%s:%s' % (mv.name, mv.version)
    cid = couts.ouvrir(ws['groupe'], ws['nom'], '%s/%s' % (ep, nom), 'deploiement', taille, config.prix(taille), n)
    store.ex('INSERT INTO deploiements (ws, endpoint, nom, modele, taille, instances, etat, cree, ports, execution, '
             'cout_id) VALUES (?,?,?,?,?,?,?,?,?,?,?)', (ws['id'], ep, nom, ref, taille, n, 'Creating', time.time(),
                                                        '[]', runtime, cid))
    trafic = store.jl(e['trafic'], {})
    trafic.setdefault(nom, 0)
    store.maj('endpoints', {'ws': ws['id'], 'nom': ep}, trafic=store.jd(trafic))
    _journal(ws, ep, nom, 'création demandée : modèle %s, %d instance(s) %s, exécution %s' % (ref, n, taille,
                                                                                            runtime))
    threading.Thread(target=_provisionner, args=(ws['id'], ep, nom, tout_le_trafic), daemon=True).start()
    return deploiement(ws, ep, nom)


def _telecharger_modele(ws, d):
    dest = dossier_dep(ws, d['endpoint'], d['nom']) / 'modele'
    if (dest / 'MLmodel').is_file():
        return dest
    nom, version = d['modele'][len('azureml:'):].rsplit(':', 1)
    espaces.client(ws)
    with espaces.VERROU_MLFLOW:
        import mlflow
        mlflow.set_tracking_uri(espaces.uri_mlflow(ws))
        mlflow.set_registry_uri(espaces.uri_mlflow(ws))
        tmp = dest.parent / 'telechargement'
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True)
        p = Path(mlflow.artifacts.download_artifacts(artifact_uri='models:/%s/%s' % (nom, version),
                                                     dst_path=str(tmp)))
        shutil.rmtree(dest, ignore_errors=True)
        shutil.move(str(p), str(dest))
        shutil.rmtree(tmp, ignore_errors=True)
    return dest


def _image_deploiement(ws, d, modele, journal):
    tag = 'amlocal/deploy-%s-%s:%s' % (re.sub(r'[^a-z0-9]+', '-', d['endpoint'].lower()),
                                       re.sub(r'[^a-z0-9]+', '-', d['nom'].lower()),
                                       re.sub(r'[^a-zA-Z0-9_.-]+', '-', d['modele'].split(':', 1)[1]))
    if subprocess.run(['docker', 'image', 'inspect', tag], capture_output=True).returncode == 0:
        return tag
    py = '%d.%d' % sys.version_info[:2]
    try:
        pe = yaml.safe_load((modele / 'python_env.yaml').read_text(encoding='utf-8'))
        m = re.match(r'(\d+\.\d+)', str(pe.get('python', '')))
        py = m.group(1) if m else py
    except Exception:
        pass
    opts, ca = processus.options_build(modele.parent)
    (modele.parent / 'Dockerfile').write_text(
        'FROM python:%s-slim\n' % py + ''.join(l + '\n' for l in ca) +
        'ENV PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1\n'
        'COPY modele /opt/ml/model\n'
        'RUN python -m pip install --no-cache-dir -r /opt/ml/model/requirements.txt\n'
        'EXPOSE 8080\n'
        'CMD ["mlflow", "models", "serve", "-m", "/opt/ml/model", "-h", "0.0.0.0", "-p", "8080", '
        '"--env-manager", "local"]\n', encoding='utf-8')
    args = ['docker', 'build', '-t', tag] + opts
    with open(journal, 'a', encoding='utf-8') as f:
        f.write('construction de l\'image %s (python:%s-slim + requirements.txt du modèle)\n' % (tag, py))
        f.flush()
        r = subprocess.run(args + [str(modele.parent)], stdout=f, stderr=subprocess.STDOUT)
    if r.returncode != 0:
        raise ErreurPlateforme("La construction de l'image d'inférence a échoué (voir les journaux du déploiement).")
    return tag


def _lancer_instances(ws, d):
    modele = _telecharger_modele(ws, d)
    dossier = modele.parent
    journal = str(dossier / 'plateforme.log')
    instances = []
    pris = [i['port'] for lst in INSTANCES.values() for i in lst]
    image = _image_deploiement(ws, d, modele, journal) if d['execution'] == 'docker' else None
    for i in range(d['instances']):
        port = processus.port_libre(config.PORT_SERVICE_MIN, pris)
        pris.append(port)
        log = str(dossier / ('instance-%d.log' % i))
        if image:
            conteneur = 'amlocal-%s-%s-%s-%d' % (ws['id'], d['endpoint'], d['nom'], i)
            subprocess.run(['docker', 'rm', '-f', conteneur], capture_output=True)
            p = processus.lancer(['docker', 'run', '--rm', '--name', conteneur, '-p', '127.0.0.1:%d:8080' % port,
                                  image], log)
            instances.append({'port': port, 'pid': p.pid, 'conteneur': conteneur})
        else:
            p = processus.lancer([sys.executable, '-m', 'mlflow', 'models', 'serve', '-m', str(modele), '-h',
                                  '127.0.0.1', '-p', str(port), '--env-manager', 'local'], log,
                                 env=espaces.env_mlflow())
            instances.append({'port': port, 'pid': p.pid})
    INSTANCES[(ws['id'], d['endpoint'], d['nom'])] = instances
    store.maj('deploiements', {'ws': ws['id'], 'endpoint': d['endpoint'], 'nom': d['nom']},
              ports=store.jd([i['port'] for i in instances]))
    delai = 900 if image else 180
    for i, inst in enumerate(instances):
        if not processus.attendre('http://127.0.0.1:%d/ping' % inst['port'], delai, inst['pid']):
            lignes = processus.fin_du_fichier(str(dossier / ('instance-%d.log' % i)), 15)
            raise ErreurPlateforme("L'instance %d du déploiement ne répond pas :\n%s" % (i, '\n'.join(lignes)))
    return instances


def _arreter_instances(ws_id, ep, nom):
    for inst in INSTANCES.pop((ws_id, ep, nom), []):
        if inst.get('conteneur'):
            subprocess.run(['docker', 'rm', '-f', inst['conteneur']], capture_output=True)
        processus.tuer(inst.get('pid'))


def _provisionner(ws_id, ep, nom, tout_le_trafic):
    ws = store.un('SELECT * FROM workspaces WHERE id=?', (ws_id,))
    d = deploiement(ws, ep, nom)
    try:
        _journal(ws, ep, nom, 'téléchargement du modèle %s' % d['modele'])
        _lancer_instances(ws, d)
        store.maj('deploiements', {'ws': ws_id, 'endpoint': ep, 'nom': nom}, etat='Succeeded')
        _journal(ws, ep, nom, 'déploiement prêt (%d instance(s))' % d['instances'])
        if tout_le_trafic:
            e = endpoint(ws, ep)
            trafic = {k: 0 for k in store.jl(e['trafic'], {})}
            trafic[nom] = 100
            store.maj('endpoints', {'ws': ws_id, 'nom': ep}, trafic=store.jd(trafic))
            _journal(ws, ep, nom, '100 %% du trafic attribué à %s' % nom)
    except Exception as e:  # noqa
        msg = e.message if isinstance(e, ErreurPlateforme) else repr(e)
        _arreter_instances(ws_id, ep, nom)
        couts.fermer(d['cout_id'])
        store.maj('deploiements', {'ws': ws_id, 'endpoint': ep, 'nom': nom}, etat='Failed', erreur=msg)
        e = store.un('SELECT * FROM endpoints WHERE ws=? AND nom=?', (ws_id, ep))
        if e:
            trafic = store.jl(e['trafic'], {})
            if trafic.get(nom):
                trafic[nom] = 0
                store.maj('endpoints', {'ws': ws_id, 'nom': ep}, trafic=store.jd(trafic))
        _journal(ws, ep, nom, 'ÉCHEC : ' + msg)


def _supprimer_deploiement(ws, d):
    _arreter_instances(ws['id'], d['endpoint'], d['nom'])
    couts.fermer(d['cout_id'])
    store.ex('DELETE FROM deploiements WHERE ws=? AND endpoint=? AND nom=?', (ws['id'], d['endpoint'], d['nom']))
    e = store.un('SELECT * FROM endpoints WHERE ws=? AND nom=?', (ws['id'], d['endpoint']))
    if e:
        trafic = store.jl(e['trafic'], {})
        trafic.pop(d['nom'], None)
        store.maj('endpoints', {'ws': ws['id'], 'nom': d['endpoint']}, trafic=store.jd(trafic))
    shutil.rmtree(dossier_dep(ws, d['endpoint'], d['nom']), ignore_errors=True)


def supprimer_deploiement(ws, ep, nom):
    e = endpoint(ws, ep)
    d = deploiement(ws, ep, nom)
    if store.jl(e['trafic'], {}).get(nom, 0) > 0 and len(deploiements(ws, ep)) > 1:
        raise ErreurPlateforme("Le déploiement « %s » reçoit encore %d %% du trafic : passez-le à 0 avant de le "
                               "supprimer (amlocal ml online-endpoint update --traffic ...)."
                               % (nom, store.jl(e['trafic'], {})[nom]), 409)
    _supprimer_deploiement(ws, d)


def journaux(ws, ep, nom, lignes=100):
    deploiement(ws, ep, nom)
    d = dossier_dep(ws, ep, nom)
    res = processus.fin_du_fichier(str(d / 'instance-0.log'), lignes)
    if not res:
        res = processus.fin_du_fichier(str(d / 'plateforme.log'), lignes)
    return '\n'.join(res)


def journal_plateforme(ws, ep, nom, lignes=200):
    return '\n'.join(processus.fin_du_fichier(str(dossier_dep(ws, ep, nom) / 'plateforme.log'), lignes))


def reprise_apres_arret():
    """Relance les instances des déploiements existants (ils sont restés « facturés » pendant l'arrêt)."""
    for d in store.tous("SELECT * FROM deploiements WHERE etat IN ('Succeeded','Creating')"):
        ws = store.un('SELECT * FROM workspaces WHERE id=?', (d['ws'],))
        if not ws:
            continue

        def relancer(ws=ws, d=d):
            try:
                espaces.demarrer_mlflow(ws)
                _lancer_instances(ws, d)
                store.maj('deploiements', {'ws': ws['id'], 'endpoint': d['endpoint'], 'nom': d['nom']},
                          etat='Succeeded')
                _journal(ws, d['endpoint'], d['nom'], 'instances relancées après redémarrage de la plateforme')
            except Exception as e:  # noqa
                _journal(ws, d['endpoint'], d['nom'], 'relance impossible : %r' % e)
        threading.Thread(target=relancer, daemon=True).start()


def arret():
    for (ws_id, ep, nom) in list(INSTANCES):
        _arreter_instances(ws_id, ep, nom)


# ------------------------------------------------------------------ appel du point de terminaison
def _choisir(ws, e, force):
    deps = {d['nom']: d for d in deploiements(ws, e['nom'])}
    if force:
        if force not in deps:
            raise ErreurPlateforme("Déploiement « %s » inexistant sur ce point de terminaison." % force, 404)
        return deps[force]
    trafic = {k: v for k, v in store.jl(e['trafic'], {}).items() if v > 0 and k in deps}
    if not trafic:
        raise ErreurPlateforme("Aucun déploiement ne reçoit de trafic : vérifiez la répartition (traffic) ou "
                               "ciblez un déploiement avec l'en-tête azureml-model-deployment.", 404)
    r = random.uniform(0, sum(trafic.values()))
    cumul = 0
    for k, v in trafic.items():
        cumul += v
        if r <= cumul:
            return deps[k]
    return deps[list(trafic)[-1]]


def _traduire(corps):
    """Format de la plateforme managée ({"input_data": ...}) -> format du serveur MLflow."""
    if isinstance(corps, dict) and 'input_data' in corps:
        v = corps['input_data']
        if isinstance(v, dict) and 'data' in v:
            ds = {'data': v['data']}
            if 'columns' in v:
                ds['columns'] = v['columns']
            if 'index' in v:
                ds['index'] = v['index']
            return {'dataframe_split': ds}, True
        return {'inputs': v}, True
    return corps, False


def appeler(nom_ep, entetes, corps_brut):
    """Renvoie (code_http, corps_texte, entetes_reponse)."""
    t0 = time.time()
    e = store.un('SELECT * FROM endpoints WHERE nom=?', (nom_ep,))
    if not e:
        return 404, _dumps({'error': 'Point de terminaison « %s » introuvable.' % nom_ep}), {}
    ws = store.un('SELECT * FROM workspaces WHERE id=?', (e['ws'],))
    auth = entetes.get('Authorization', '')
    cle = auth[7:].strip() if auth.lower().startswith('bearer ') else entetes.get('api-key', '')
    if cle not in (e['cle1'], e['cle2']):
        return 401, _dumps({'message': 'Clé absente ou invalide : en-tête « Authorization: Bearer CLE ».'}), {}
    try:
        d = _choisir(ws, e, entetes.get('azureml-model-deployment'))
    except ErreurPlateforme as err:
        return err.code, _dumps({'message': err.message}), {}
    entetes_rep = {'azureml-model-deployment': d['nom']}
    instances = INSTANCES.get((ws['id'], e['nom'], d['nom'])) or []
    if d['etat'] != 'Succeeded' or not instances:
        code, texte = 503, _dumps({'message': 'Le déploiement %s n\'est pas prêt (état %s).' % (d['nom'],
                                                                                                  d['etat'])})
    else:
        try:
            corps = json.loads(corps_brut.decode('utf-8') or '{}')
        except ValueError:
            corps = None
        if corps is None:
            code, texte = 400, _dumps({'message': 'Le corps de la requête doit être du JSON.'})
        else:
            envoye, traduit = _traduire(corps)
            k = (ws['id'], e['nom'], d['nom'])
            TOUR[k] = (TOUR.get(k, -1) + 1) % len(instances)
            inst = instances[TOUR[k]]
            req = urllib.request.Request('http://127.0.0.1:%d/invocations' % inst['port'],
                                         data=_dumps(envoye).encode('utf-8'),
                                         headers={'Content-Type': 'application/json'})
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    code, texte = r.status, r.read().decode('utf-8')
            except urllib.error.HTTPError as err:
                code, texte = err.code, err.read().decode('utf-8', 'replace')
            except Exception as err:  # noqa
                code, texte = 502, _dumps({'message': 'Instance injoignable : %r' % err})
            if code == 200 and traduit:
                try:
                    texte = _dumps(json.loads(texte).get('predictions'))
                except (ValueError, AttributeError):
                    pass
    ms = (time.time() - t0) * 1000
    store.ex('INSERT INTO requetes (ws, endpoint, deploiement, t, ms, code) VALUES (?,?,?,?,?,?)',
             (ws['id'], e['nom'], d['nom'], time.time(), ms, code))
    _journal(ws, e['nom'], d['nom'], 'requête %d en %.0f ms' % (code, ms))
    return code, texte, entetes_rep


def statistiques(ws, ep, minutes=60):
    t = time.time()
    lignes = store.tous('SELECT * FROM requetes WHERE ws=? AND endpoint=? ORDER BY t', (ws['id'], ep))
    res = {}
    for d in [x['nom'] for x in deploiements(ws, ep)] + sorted({l['deploiement'] for l in lignes}):
        ls = [l for l in lignes if l['deploiement'] == d]
        if d in res:
            continue
        ms = sorted(l['ms'] for l in ls)
        res[d] = {'requetes': len(ls), 'erreurs': sum(l['code'] >= 400 for l in ls),
                  'latence_moy_ms': round(sum(ms) / len(ms), 1) if ms else None,
                  'latence_p95_ms': round(ms[int(0.95 * (len(ms) - 1))], 1) if ms else None,
                  'taux_erreur': round(sum(l['code'] >= 400 for l in ls) / len(ls), 3) if ls else None,
                  'par_minute': [sum(1 for l in ls if t - (i + 1) * 60 < l['t'] <= t - i * 60)
                                 for i in range(minutes - 1, -1, -1)]}
    return res
