"""API REST appelée par la commande amlocal (et utilisable directement)."""
import traceback

from flask import Blueprint, jsonify, request

from . import calcul, config, couts, espaces, service, store
from .schemas import ErreurPlateforme

bp = Blueprint('api', __name__, url_prefix='/api')
P = '/groupes/<g>/workspaces/<w>'


@bp.errorhandler(ErreurPlateforme)
def _erreur(e):
    return jsonify(e.json()), e.code


@bp.errorhandler(Exception)
def _erreur_inattendue(e):
    traceback.print_exc()
    return jsonify({'error': {'code': 500, 'message': 'Erreur interne de la plateforme : %r' % e}}), 500


def corps():
    return request.get_json(silent=True) or {}


def ws_de(g, w):
    return espaces.workspace(g, w)


@bp.get('/sante')
def sante():
    return jsonify({'ok': True, 'version': config.VERSION, 'execution': calcul.execution_courante(),
                    'home': str(config.HOME)})


@bp.get('/compte')
def compte():
    return jsonify(espaces.compte())


@bp.put('/parametres')
def parametres():
    ex = corps().get('execution')
    if ex not in ('process', 'docker'):
        raise ErreurPlateforme("execution doit valoir process ou docker.")
    store.set_meta('execution', ex)
    return jsonify({'execution': ex})


@bp.get('/couts')
def api_couts():
    return jsonify(dict(couts.resume(), par_ressource=couts.par_ressource(),
                        par_jour=[{'jour': j.isoformat(), 'cout': round(c, 4)} for j, c in couts.par_jour()]))


# ---------------------------------------------------------------- groupes et workspaces
@bp.get('/groupes')
def groupes():
    return jsonify([espaces.vue_groupe(g) for g in espaces.groupes()])


@bp.put('/groupes/<g>')
def creer_groupe(g):
    return jsonify(espaces.vue_groupe(espaces.creer_groupe(g, corps().get('region'))))


@bp.get('/groupes/<g>')
def groupe(g):
    return jsonify(espaces.vue_groupe(espaces.groupe(g)))


@bp.delete('/groupes/<g>')
def supprimer_groupe(g):
    r = espaces.supprimer_groupe(g, attendre=request.args.get('attendre', '1') == '1')
    return jsonify(r)


@bp.get('/workspaces')
def tous_ws():
    return jsonify([espaces.vue_workspace(w) for w in espaces.workspaces(request.args.get('groupe'))])


@bp.put(P)
def creer_ws(g, w):
    c = corps()
    return jsonify(espaces.vue_workspace(espaces.creer_workspace(w, g, c.get('region'), c.get('attendre', True))))


@bp.get(P)
def voir_ws(g, w):
    espaces.groupe(g)
    ws = store.un('SELECT * FROM workspaces WHERE groupe=? AND nom=?', (g, w))
    if not ws:
        raise ErreurPlateforme("L'espace de travail « %s » est introuvable dans le groupe « %s »." % (w, g), 404)
    return jsonify(espaces.vue_workspace(ws))


@bp.delete(P)
def supprimer_ws(g, w):
    espaces.supprimer_workspace(ws_de(g, w))
    return jsonify(None)


# ---------------------------------------------------------------- calcul
@bp.get(P + '/calculs')
def calculs(g, w):
    ws = ws_de(g, w)
    return jsonify([calcul.vue_calcul(ws, c) for c in calcul.calculs(ws)])


@bp.post(P + '/calculs')
def creer_calcul(g, w):
    ws = ws_de(g, w)
    c = corps()
    return jsonify(calcul.vue_calcul(ws, calcul.creer_calcul(ws, c.get('doc') or {}, c.get('fichier', 'paramètres'))))


@bp.get(P + '/calculs/<n>')
def voir_calcul(g, w, n):
    ws = ws_de(g, w)
    return jsonify(calcul.vue_calcul(ws, calcul.calcul(ws, n)))


@bp.patch(P + '/calculs/<n>')
def maj_calcul(g, w, n):
    ws = ws_de(g, w)
    c = corps()
    return jsonify(calcul.vue_calcul(ws, calcul.maj_calcul(ws, n, c.get('min_instances'), c.get('max_instances'),
                                                          c.get('idle_time_before_scale_down'))))


@bp.delete(P + '/calculs/<n>')
def supprimer_calcul(g, w, n):
    calcul.supprimer_calcul(ws_de(g, w), n)
    return jsonify(None)


@bp.post(P + '/calculs/<n>/<action>')
def action_calcul(g, w, n, action):
    ws = ws_de(g, w)
    if action not in ('start', 'stop'):
        raise ErreurPlateforme('Action inconnue : %s' % action, 404)
    return jsonify(calcul.vue_calcul(ws, calcul.demarrer_arreter(ws, n, action == 'start')))


@bp.get(P + '/calculs/<n>/noeuds')
def noeuds(g, w, n):
    ws = ws_de(g, w)
    calcul.calcul(ws, n)
    return jsonify([{'node_id': x['id'], 'node_state': {'demarrage': 'preparing', 'inactif': 'idle',
                                                         'occupe': 'running'}[x['etat']],
                     'run_id': x['job'], 'since': espaces.iso(x['depuis'])} for x in calcul.noeuds(ws, n)])


# ---------------------------------------------------------------- données et environnements
@bp.get(P + '/donnees')
def donnees(g, w):
    ws = ws_de(g, w)
    return jsonify([espaces.vue_donnee(ws, d) for d in espaces.donnees(ws, request.args.get('nom'))])


@bp.post(P + '/donnees')
def creer_donnees(g, w):
    ws = ws_de(g, w)
    c = corps()
    return jsonify(espaces.vue_donnee(ws, espaces.creer_donnees(ws, c.get('nom'), c.get('version'), c.get('type'),
                                                               c.get('chemin', ''), c.get('description'))))


@bp.get(P + '/donnees/<n>')
def voir_donnees(g, w, n):
    ws = ws_de(g, w)
    return jsonify(espaces.vue_donnee(ws, espaces.donnee(ws, n, request.args.get('version'))))


@bp.get(P + '/environnements')
def envs(g, w):
    ws = ws_de(g, w)
    return jsonify([espaces.vue_environnement(ws, e) for e in espaces.environnements(ws)])


@bp.post(P + '/environnements')
def creer_env(g, w):
    ws = ws_de(g, w)
    c = corps()
    return jsonify(espaces.vue_environnement(ws, espaces.creer_environnement(
        ws, c.get('doc') or {}, c.get('base', '.'), c.get('fichier', 'env.yml'), c.get('version'))))


@bp.get(P + '/environnements/<n>')
def voir_env(g, w, n):
    ws = ws_de(g, w)
    return jsonify(espaces.vue_environnement(ws, espaces.environnement(ws, n, request.args.get('version'))))


# ---------------------------------------------------------------- jobs
@bp.get(P + '/jobs')
def jobs(g, w):
    ws = ws_de(g, w)
    return jsonify([calcul.vue_job(ws, j) for j in calcul.jobs(ws, request.args.get('max'))])


@bp.post(P + '/jobs')
def creer_job(g, w):
    ws = ws_de(g, w)
    c = corps()
    return jsonify(calcul.vue_job(ws, calcul.creer_job(ws, c.get('doc') or {}, c.get('base', '.'), c.get('nom'),
                                                      c.get('fichier', 'job.yml'))))


@bp.get(P + '/jobs/<n>')
def voir_job(g, w, n):
    ws = ws_de(g, w)
    j = calcul.job(ws, n)
    v = calcul.vue_job(ws, j)
    v['evenements'] = store.jl(j['evenements'], [])
    return jsonify(v)


@bp.post(P + '/jobs/<n>/annuler')
def annuler_job(g, w, n):
    ws = ws_de(g, w)
    return jsonify(calcul.vue_job(ws, calcul.annuler(ws, n)))


@bp.get(P + '/jobs/<n>/journal')
def journal_job(g, w, n):
    ws = ws_de(g, w)
    j = calcul.job(ws, n)
    texte, pos = calcul.journal_job(ws, n, int(request.args.get('depuis', 0)))
    return jsonify({'texte': texte, 'position': pos, 'statut': j['statut'],
                    'evenements': store.jl(j['evenements'], [])})


# ---------------------------------------------------------------- modèles
@bp.get(P + '/modeles')
def modeles(g, w):
    return jsonify(espaces.modeles(ws_de(g, w)))


@bp.post(P + '/modeles')
def creer_modele(g, w):
    ws = ws_de(g, w)
    c = corps()
    return jsonify(espaces.creer_modele(ws, c.get('nom'), c.get('chemin', ''), c.get('type') or 'mlflow_model',
                                        c.get('version'), c.get('description')))


@bp.get(P + '/modeles/<n>')
def voir_modele(g, w, n):
    ws = ws_de(g, w)
    return jsonify(espaces.vue_modele(ws, espaces.modele(ws, n, request.args.get('version'))))


@bp.get(P + '/modeles/<n>/versions')
def versions_modele(g, w, n):
    return jsonify(espaces.versions_modele(ws_de(g, w), n))


# ---------------------------------------------------------------- points de terminaison
@bp.get(P + '/endpoints')
def endpoints(g, w):
    ws = ws_de(g, w)
    return jsonify([service.vue_endpoint(ws, e) for e in service.endpoints(ws)])


@bp.post(P + '/endpoints')
def creer_endpoint(g, w):
    ws = ws_de(g, w)
    c = corps()
    return jsonify(service.vue_endpoint(ws, service.creer_endpoint(ws, c.get('doc') or {},
                                                                  c.get('fichier', 'endpoint.yml'))))


@bp.get(P + '/endpoints/<n>')
def voir_endpoint(g, w, n):
    ws = ws_de(g, w)
    return jsonify(service.vue_endpoint(ws, service.endpoint(ws, n)))


@bp.patch(P + '/endpoints/<n>')
def maj_endpoint(g, w, n):
    ws = ws_de(g, w)
    c = corps()
    e = service.endpoint(ws, n)
    if c.get('trafic') is not None:
        e = service.maj_trafic(ws, n, c['trafic'])
    if c.get('description') is not None:
        store.maj('endpoints', {'ws': ws['id'], 'nom': n}, description=c['description'])
        e = service.endpoint(ws, n)
    return jsonify(service.vue_endpoint(ws, e))


@bp.delete(P + '/endpoints/<n>')
def supprimer_endpoint(g, w, n):
    service.supprimer_endpoint(ws_de(g, w), n)
    return jsonify(None)


@bp.get(P + '/endpoints/<n>/cles')
def cles(g, w, n):
    return jsonify(service.cles(ws_de(g, w), n))


@bp.post(P + '/endpoints/<n>/cles')
def regenerer(g, w, n):
    return jsonify(service.regenerer_cle(ws_de(g, w), n, corps().get('type', 'primary')))


@bp.get(P + '/endpoints/<n>/statistiques')
def stats(g, w, n):
    ws = ws_de(g, w)
    service.endpoint(ws, n)
    return jsonify(service.statistiques(ws, n))


@bp.get(P + '/endpoints/<e>/deploiements')
def deploiements(g, w, e):
    ws = ws_de(g, w)
    service.endpoint(ws, e)
    return jsonify([service.vue_deploiement(ws, d) for d in service.deploiements(ws, e)])


@bp.post(P + '/deploiements')
def creer_deploiement(g, w):
    ws = ws_de(g, w)
    c = corps()
    return jsonify(service.vue_deploiement(ws, service.creer_deploiement(ws, c.get('doc') or {},
                                                                        bool(c.get('tout_le_trafic')),
                                                                        c.get('fichier', 'deployment.yml'))))


@bp.get(P + '/endpoints/<e>/deploiements/<d>')
def voir_deploiement(g, w, e, d):
    ws = ws_de(g, w)
    return jsonify(service.vue_deploiement(ws, service.deploiement(ws, e, d)))


@bp.delete(P + '/endpoints/<e>/deploiements/<d>')
def supprimer_deploiement(g, w, e, d):
    service.supprimer_deploiement(ws_de(g, w), e, d)
    return jsonify(None)


@bp.get(P + '/endpoints/<e>/deploiements/<d>/journaux')
def journaux(g, w, e, d):
    ws = ws_de(g, w)
    return jsonify({'journaux': service.journaux(ws, e, d, int(request.args.get('lignes', 100)))})
