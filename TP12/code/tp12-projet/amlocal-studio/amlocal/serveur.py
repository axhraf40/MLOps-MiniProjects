"""Application Flask : API, studio web et adresse d'appel des points de terminaison."""
import atexit
import logging
import signal
import sys
import threading

from flask import Flask, Response, request

from . import calcul, config, couts, espaces, processus, service, store


def creer_app():
    app = Flask(__name__)
    app.secret_key = store.meta('secret') or _secret()
    from . import api, studio
    app.register_blueprint(api.bp)
    app.register_blueprint(studio.bp)

    @app.post('/endpoints/<nom>/score')
    def score(nom):
        code, texte, entetes = service.appeler(nom, request.headers, request.get_data())
        return Response(texte, status=code, mimetype='application/json', headers=entetes)

    return app


def _secret():
    import secrets
    s = secrets.token_hex(16)
    store.set_meta('secret', s)
    return s


def demarrage():
    store.cnx()
    espaces.abonnement()
    calcul.reprise_apres_arret()

    def mlflows():
        for ws in store.tous("SELECT * FROM workspaces WHERE etat='Succeeded'"):
            try:
                espaces.demarrer_mlflow(ws)
            except Exception as e:  # noqa
                print('[plateforme] MLflow de %s : %s' % (ws['nom'], e), file=sys.stderr)
        service.reprise_apres_arret()
    threading.Thread(target=mlflows, daemon=True).start()
    for ws in store.tous("SELECT * FROM workspaces WHERE etat IN ('Creating','Deleting')"):
        store.maj('workspaces', {'id': ws['id']}, etat='Failed')
    calcul.demarrer_ordonnanceur()


_ARRETE = {'fait': False}


def arret(*_):
    if _ARRETE['fait']:
        return
    _ARRETE['fait'] = True
    actives = couts.actives()
    deps = [a for a in actives if a['type'] == 'deploiement']
    calcul.arret()
    service.arret()
    for wid in list(espaces.PROCS_MLFLOW):
        espaces.arreter_mlflow(wid)
    store.set_meta('battement', __import__('time').time())
    if deps:
        print('\nATTENTION : %d déploiement(s) existent encore : %s' % (len(deps), ', '.join(d['ressource']
                                                                                          for d in deps)))
        print('Comme dans le cloud, ils continuent de « coûter » même plateforme arrêtée '
              '(%.3f USD/h simulés). Supprimez-les.' % sum(d['prix'] * d['qte'] for d in deps))


def lancer(port=None, execution=None, ouvrir=False):
    if port:
        config.PORT = port
        config.URL = 'http://%s:%d' % (config.HOTE, port)
    if processus.repond(config.URL + '/api/sante'):
        print('La plateforme tourne déjà sur %s' % config.URL)
        return 1
    if execution:
        store.set_meta('execution', execution)
    if store.meta('execution', 'process') == 'docker':
        ok, msg = processus.docker_disponible()
        print('Exécution Docker : %s' % (msg if ok else 'INDISPONIBLE — ' + msg))
    demarrage()
    app = creer_app()
    logging.getLogger('werkzeug').setLevel(logging.WARNING)
    import flask.cli
    flask.cli.show_server_banner = lambda *a, **k: None
    atexit.register(arret)
    if not config.WINDOWS:
        signal.signal(signal.SIGTERM, lambda *a: (arret(), sys.exit(0)))
    print('%s %s — studio : %s  (données : %s)' % (config.NOM, config.VERSION, config.URL, config.HOME))
    print('Exécution des jobs et déploiements : %s. Arrêt : Ctrl+C.' % store.meta('execution', 'process'))
    if ouvrir:
        import webbrowser
        threading.Timer(1.0, lambda: webbrowser.open(config.URL)).start()
    try:
        app.run(host=config.HOTE, port=config.PORT, threaded=True, use_reloader=False)
    except KeyboardInterrupt:
        pass
    finally:
        arret()
    return 0
