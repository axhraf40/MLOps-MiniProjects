"""Studio web : la même organisation qu'un studio ML managé (données, calcul, jobs, modèles, points de
terminaison, coûts), servie en local."""
import csv
import io
import json
import tempfile
import time
from pathlib import Path

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from . import calcul, config, couts, espaces, processus, service, store
from .schemas import ErreurPlateforme

bp = Blueprint('studio', __name__, template_folder='templates', static_folder='static',
               static_url_path='/static/studio')


# ------------------------------------------------------------------ filtres et contexte
@bp.app_template_filter('date')
def f_date(t):
    return time.strftime('%d/%m/%Y %H:%M:%S', time.localtime(t)) if t else '—'


@bp.app_template_filter('heure')
def f_heure(t):
    return time.strftime('%H:%M:%S', time.localtime(t)) if t else '—'


@bp.app_template_filter('duree')
def f_duree(s):
    if s is None:
        return '—'
    s = int(max(0, s))
    if s < 60:
        return '%d s' % s
    if s < 3600:
        return '%d min %02d s' % (s // 60, s % 60)
    if s < 86400:
        return '%d h %02d min' % (s // 3600, (s % 3600) // 60)
    return '%d j %d h' % (s // 86400, (s % 86400) // 3600)


@bp.app_template_filter('usd')
def f_usd(v):
    if v is None:
        return '—'
    return ('%.4f' % v if abs(v) < 1 else '%.2f' % v).replace('.', ',') + ' $'


@bp.app_template_filter('nombre')
def f_nombre(v):
    if isinstance(v, float):
        return ('%.4f' % v).rstrip('0').rstrip('.').replace('.', ',')
    return v


@bp.app_template_filter('json')
def f_json(v):
    return json.dumps(v, indent=2, ensure_ascii=False)


@bp.app_context_processor
def contexte():
    actives = [a for a in couts.actives() if a['type'] != 'workspace']
    regroupees = {}
    for a in actives:
        regroupees[a['ressource']] = regroupees.get(a['ressource'], 0) + a['qte']
    noms = ['%s ×%d' % (k, n) if n > 1 else k for k, n in regroupees.items()]
    return {'NOM': config.NOM, 'VERSION': config.VERSION, 'URL': config.URL,
            'facturees': actives, 'facturees_noms': noms, 'facture_jour': sum(a['prix'] * a['qte'] for a in actives) * 24,
            'credit': couts.credit_restant(), 'credit_initial': config.CREDIT_INITIAL,
            'execution': calcul.execution_courante(), 'tous_ws': espaces.workspaces()}


def joli_json(corps):
    """JSON lisible : une ligne par clé, les listes de valeurs sur une ligne."""
    d = corps.get('input_data') if isinstance(corps, dict) else None
    if isinstance(d, dict):
        lignes = ['    "%s": %s' % (k, json.dumps(v, ensure_ascii=False)) for k, v in d.items()]
        return '{\n  "input_data": {\n' + ',\n'.join(lignes) + '\n  }\n}'
    return json.dumps(corps, ensure_ascii=False, indent=2)


def ws_ou_404(g, w):
    ws = store.un('SELECT * FROM workspaces WHERE groupe=? AND nom=?', (g, w))
    if not ws:
        abort(404)
    if ws['etat'] != 'Succeeded':
        flash("L'espace de travail %s est dans l'état %s." % (w, ws['etat']), 'info')
    return ws


def retour(defaut):
    return redirect(request.form.get('retour') or request.referrer or defaut)


def action(fonction, succes=None, defaut='/'):
    try:
        r = fonction()
        if succes:
            flash(succes, 'ok')
        return r
    except ErreurPlateforme as e:
        flash(e.message, 'erreur')
    except Exception as e:  # noqa
        flash('Erreur : %r' % e, 'erreur')
    return None


# ------------------------------------------------------------------ petits graphiques SVG
def svg_ligne(points, largeur=520, hauteur=170, couleur='#2f6fde'):
    if len(points) < 2:
        return ''
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    if y1 == y0:
        y1 = y0 + 1
    if x1 == x0:
        x1 = x0 + 1
    g, d, h, b = 46, 12, 12, 26
    def X(x): return g + (x - x0) / (x1 - x0) * (largeur - g - d)
    def Y(y): return h + (1 - (y - y0) / (y1 - y0)) * (hauteur - h - b)
    chemin = ' '.join('%s%.1f,%.1f' % ('M' if i == 0 else 'L', X(x), Y(y)) for i, (x, y) in enumerate(points))
    lignes = ''.join('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" class="grille"/><text x="%d" y="%.1f" '
                     'class="axe" text-anchor="end">%s</text>' % (g, largeur - d, Y(v), Y(v), g - 6, Y(v) + 4,
                                                                    ('%.3g' % v).replace('.', ','))
                     for v in (y0, (y0 + y1) / 2, y1))
    return ('<svg viewBox="0 0 %d %d" class="graphe">%s<path d="%s" fill="none" stroke="%s" stroke-width="2"/>'
            '<text x="%d" y="%d" class="axe">%s</text><text x="%d" y="%d" class="axe" text-anchor="end">%s</text>'
            '</svg>' % (largeur, hauteur, lignes, chemin, couleur, g, hauteur - 6, x0, largeur - d, hauteur - 6, x1))


def svg_barres(valeurs, etiquettes, largeur=620, hauteur=170, couleur='#2f6fde', fmt=lambda v: '%g' % v):
    if not valeurs:
        return ''
    m = max(valeurs) or 1
    g, d, h, b = 8, 8, 18, 30
    n = len(valeurs)
    pas = (largeur - g - d) / n
    out = []
    for i, (v, e) in enumerate(zip(valeurs, etiquettes)):
        hh = (hauteur - h - b) * v / m
        x = g + i * pas + pas * 0.15
        out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="2" fill="%s"><title>%s : %s</title></rect>'
                   % (x, hauteur - b - hh, pas * 0.7, max(hh, 0.5 if v else 0), couleur, e, fmt(v)))
        if e:
            out.append('<text x="%.1f" y="%d" class="axe" text-anchor="middle">%s</text>' % (x + pas * 0.35,
                                                                                            hauteur - 12, e))
    out.append('<text x="%d" y="12" class="axe">max %s</text>' % (g, fmt(m)))
    return '<svg viewBox="0 0 %d %d" class="graphe">%s</svg>' % (largeur, hauteur, ''.join(out))


# ------------------------------------------------------------------ accueil et ressources globales
@bp.get('/')
def accueil():
    groupes = espaces.groupes()
    wss = espaces.workspaces()
    rafraichir = any(w['etat'] in ('Creating', 'Deleting') for w in wss) or any(g['etat'] == 'Deleting'
                                                                                 for g in groupes)
    return render_template('accueil.html', groupes=groupes, wss=wss, regions=config.REGIONS,
                           resume=couts.resume(), rafraichir=rafraichir)


@bp.post('/ui/groupe')
def ui_groupe():
    action(lambda: espaces.creer_groupe(request.form['nom'].strip(), request.form.get('region')),
           'Groupe de ressources créé.')
    return redirect(url_for('studio.accueil'))


@bp.post('/ui/groupe/<g>/supprimer')
def ui_groupe_supprimer(g):
    action(lambda: espaces.supprimer_groupe(g, attendre=False), 'Suppression du groupe %s lancée.' % g)
    return redirect(url_for('studio.accueil'))


@bp.post('/ui/workspace')
def ui_workspace():
    action(lambda: espaces.creer_workspace(request.form['nom'].strip(), request.form['groupe'], attendre=False),
           'Création de l\'espace de travail lancée.')
    return redirect(url_for('studio.accueil'))


@bp.post('/ui/ws/<g>/<w>/supprimer')
def ui_ws_supprimer(g, w):
    ws = ws_ou_404(g, w)
    action(lambda: espaces.supprimer_workspace(ws), 'Espace de travail supprimé.')
    return redirect(url_for('studio.accueil'))


@bp.get('/couts')
def page_couts():
    jours = couts.par_jour(14)
    graphe = svg_barres([c for _, c in jours], [j.strftime('%d/%m') for j, _ in jours], couleur='#c9821b',
                        fmt=lambda v: f_usd(v))
    return render_template('couts.html', resume=couts.resume(), lignes=couts.par_ressource(), graphe=graphe,
                           prix=sorted(config.PRIX.items(), key=lambda kv: kv[1]), prix_ws=config.PRIX_WORKSPACE)


@bp.get('/parametres')
def page_parametres():
    ok, msg = processus.docker_disponible()
    return render_template('parametres.html', docker_ok=ok, docker_msg=msg, config=config)


@bp.post('/parametres')
def ui_parametres():
    ex = request.form.get('execution')
    if ex in ('process', 'docker'):
        store.set_meta('execution', ex)
        flash('Exécution des nouveaux jobs et déploiements : %s.' % ex, 'ok')
    return redirect(url_for('studio.page_parametres'))


# ------------------------------------------------------------------ espace de travail
@bp.get('/ws/<g>/<w>/')
def apercu(g, w):
    ws = ws_ou_404(g, w)
    try:
        nb_modeles = len(espaces.modeles(ws))
    except Exception:
        nb_modeles = '?'
    compte = {'donnees': len(espaces.donnees(ws)), 'environnements': len(espaces.environnements(ws)),
              'calculs': len(calcul.calculs(ws)), 'jobs': len(calcul.jobs(ws)), 'modeles': nb_modeles,
              'endpoints': len(service.endpoints(ws))}
    return render_template('ws_apercu.html', ws=ws, compte=compte, jobs=calcul.jobs(ws, 5),
                           cout_ws=couts.total(ws['groupe'], ws['nom']), mlflow=espaces.uri_mlflow(ws),
                           par_heure=couts.par_heure_actif(ws['groupe'], ws['nom']))


@bp.get('/ws/<g>/<w>/donnees')
def page_donnees(g, w):
    ws = ws_ou_404(g, w)
    return render_template('ws_donnees.html', ws=ws, donnees=espaces.donnees(ws))


@bp.post('/ws/<g>/<w>/donnees')
def ui_donnees(g, w):
    ws = ws_ou_404(g, w)
    f = request.files.get('fichier')
    if not f or not f.filename:
        flash('Choisissez un fichier.', 'erreur')
        return redirect(url_for('studio.page_donnees', g=g, w=w))
    tmp = Path(tempfile.mkdtemp())
    chemin = tmp / Path(f.filename).name
    f.save(chemin)
    action(lambda: espaces.creer_donnees(ws, request.form['nom'].strip(), request.form.get('version') or None,
                                         'uri_file', str(chemin), request.form.get('description')),
           'Données enregistrées.')
    return redirect(url_for('studio.page_donnees', g=g, w=w))


@bp.get('/ws/<g>/<w>/donnees/<n>')
def page_donnee(g, w, n):
    ws = ws_ou_404(g, w)
    try:
        d = espaces.donnee(ws, n, request.args.get('version'))
    except ErreurPlateforme as e:
        flash(e.message, 'erreur')
        return redirect(url_for('studio.page_donnees', g=g, w=w))
    apercu_csv, nb = None, None
    p = Path(d['chemin'])
    if p.is_file() and p.suffix.lower() in ('.csv', '.txt', '.tsv'):
        with open(p, encoding='utf-8', errors='replace') as fh:
            texte = fh.read(2_000_000)
        lignes = list(csv.reader(io.StringIO(texte), delimiter='\t' if p.suffix == '.tsv' else ','))
        apercu_csv = lignes[:16]
        nb = max(0, texte.count('\n') - 1)
    return render_template('ws_donnee.html', ws=ws, d=d, versions=espaces.donnees(ws, n), apercu=apercu_csv,
                           nb=nb, taille=p.stat().st_size if p.is_file() else None,
                           ref=espaces.vue_donnee(ws, d))


@bp.get('/ws/<g>/<w>/environnements')
def page_envs(g, w):
    ws = ws_ou_404(g, w)
    return render_template('ws_envs.html', ws=ws, envs=espaces.environnements(ws))


@bp.get('/ws/<g>/<w>/environnements/<n>')
def page_env(g, w, n):
    ws = ws_ou_404(g, w)
    e = espaces.environnement(ws, n, request.args.get('version'))
    versions = sorted(store.tous('SELECT * FROM environnements WHERE ws=? AND nom=?', (ws['id'], n)),
                      key=lambda x: espaces.tri_version(x['version']))
    return render_template('ws_env.html', ws=ws, e=e, versions=versions)


# ------------------------------------------------------------------ calcul
@bp.get('/ws/<g>/<w>/calcul')
def page_calcul(g, w):
    ws = ws_ou_404(g, w)
    cs = [dict(c, vue=calcul.vue_calcul(ws, c), noeuds=calcul.noeuds(ws, c['nom'])) for c in calcul.calculs(ws)]
    rafraichir = any(c['noeuds'] for c in cs)
    return render_template('ws_calcul.html', ws=ws, calculs=cs, tailles=sorted(config.PRIX.items(),
                                                                              key=lambda kv: kv[1]),
                           rafraichir=rafraichir, maintenant=time.time(), delai=config.DELAI_NOEUD)


@bp.post('/ws/<g>/<w>/calcul')
def ui_calcul(g, w):
    ws = ws_ou_404(g, w)
    f = request.form
    doc = {'name': f['nom'].strip(), 'type': f.get('type', 'amlcompute'), 'size': f.get('taille')}
    if doc['type'] == 'amlcompute':
        doc.update(min_instances=int(f.get('min') or 0), max_instances=int(f.get('max') or 2),
                   idle_time_before_scale_down=int(f.get('inactivite') or 120))
    action(lambda: calcul.creer_calcul(ws, doc), 'Ressource de calcul créée.')
    return redirect(url_for('studio.page_calcul', g=g, w=w))


@bp.post('/ws/<g>/<w>/calcul/<n>/<op>')
def ui_calcul_op(g, w, n, op):
    ws = ws_ou_404(g, w)
    if op == 'supprimer':
        action(lambda: calcul.supprimer_calcul(ws, n), 'Ressource %s supprimée.' % n)
    elif op in ('start', 'stop'):
        action(lambda: calcul.demarrer_arreter(ws, n, op == 'start'), 'Instance %s : %s.' % (
            n, 'démarrage' if op == 'start' else 'arrêt'))
    elif op == 'maj':
        f = request.form
        action(lambda: calcul.maj_calcul(ws, n, f.get('min'), f.get('max'), f.get('inactivite')),
               'Cluster %s mis à jour.' % n)
    return redirect(url_for('studio.page_calcul', g=g, w=w))


# ------------------------------------------------------------------ jobs
@bp.get('/ws/<g>/<w>/jobs')
def page_jobs(g, w):
    ws = ws_ou_404(g, w)
    js = calcul.jobs(ws)
    metriques = {}
    for j in js[:30]:
        if j['statut'] == 'Completed' and j['run_id']:
            try:
                metriques[j['nom']] = espaces.client(ws).get_run(j['run_id']).data.metrics
            except Exception:
                pass
    cles = sorted({k for m in metriques.values() for k in m if not k.startswith('training_')})[:4]
    rafraichir = any(j['statut'] not in calcul.FINAUX for j in js)
    return render_template('ws_jobs.html', ws=ws, jobs=js, metriques=metriques, cles=cles, rafraichir=rafraichir,
                           maintenant=time.time())


@bp.get('/ws/<g>/<w>/jobs/<n>')
def page_job(g, w, n):
    ws = ws_ou_404(g, w)
    try:
        j = calcul.job(ws, n)
    except ErreurPlateforme as e:
        flash(e.message, 'erreur')
        return redirect(url_for('studio.page_jobs', g=g, w=w))
    onglet = request.args.get('onglet', 'apercu')
    run = calcul.details_run(ws, j)
    graphes = {}
    if run and onglet == 'metriques':
        graphes = {k: svg_ligne(v) for k, v in run['historiques'].items()}
    texte, _ = calcul.journal_job(ws, n)
    return render_template('ws_job.html', ws=ws, j=j, vue=calcul.vue_job(ws, j), run=run, onglet=onglet,
                           graphes=graphes, journal=texte[-200000:], evenements=store.jl(j['evenements'], []),
                           mlflow=espaces.uri_mlflow(ws), finaux=calcul.FINAUX, maintenant=time.time(),
                           yaml_job=j['yaml'])


@bp.post('/ws/<g>/<w>/jobs/<n>/annuler')
def ui_annuler(g, w, n):
    ws = ws_ou_404(g, w)
    action(lambda: calcul.annuler(ws, n), 'Annulation demandée.')
    return redirect(url_for('studio.page_job', g=g, w=w, n=n))


@bp.post('/ws/<g>/<w>/jobs/<n>/enregistrer')
def ui_enregistrer(g, w, n):
    ws = ws_ou_404(g, w)
    nom = request.form['nom'].strip()
    chemin = 'azureml://jobs/%s/outputs/artifacts/%s' % (n, request.form.get('modele', 'model'))
    r = action(lambda: espaces.creer_modele(ws, nom, chemin), None)
    if r:
        flash('Modèle %s version %s enregistré.' % (r['name'], r['version']), 'ok')
        return redirect(url_for('studio.page_modele', g=g, w=w, n=r['name'], version=r['version']))
    return redirect(url_for('studio.page_job', g=g, w=w, n=n, onglet='sorties'))


# ------------------------------------------------------------------ modèles
@bp.get('/ws/<g>/<w>/modeles')
def page_modeles(g, w):
    ws = ws_ou_404(g, w)
    return render_template('ws_modeles.html', ws=ws, modeles=espaces.modeles(ws))


@bp.get('/ws/<g>/<w>/modeles/<n>')
def page_modele(g, w, n):
    ws = ws_ou_404(g, w)
    try:
        versions = espaces.versions_modele(ws, n)
    except ErreurPlateforme as e:
        flash(e.message, 'erreur')
        return redirect(url_for('studio.page_modeles', g=g, w=w))
    v = request.args.get('version') or versions[-1]['version']
    m = next((x for x in versions if x['version'] == str(v)), versions[-1])
    mlmodel, signature = None, None
    try:
        c = espaces.client(ws)
        mv = c.get_model_version(n, m['version'])
        import yaml
        with espaces.VERROU_MLFLOW:
            import mlflow
            mlflow.set_tracking_uri(espaces.uri_mlflow(ws))
            mlflow.set_registry_uri(espaces.uri_mlflow(ws))
            d = tempfile.mkdtemp()
            p = mlflow.artifacts.download_artifacts(artifact_uri='models:/%s/%s/MLmodel' % (n, m['version']),
                                                    dst_path=d)
        mlmodel = Path(p).read_text(encoding='utf-8')
        sig = (yaml.safe_load(mlmodel) or {}).get('signature') or {}
        signature = {k: json.loads(sig[k]) for k in ('inputs', 'outputs') if sig.get(k)}
        del mv
    except Exception:
        pass
    utilisations = [d for e in service.endpoints(ws) for d in service.deploiements(ws, e['nom'])
                    if d['modele'] == 'azureml:%s:%s' % (n, m['version'])]
    return render_template('ws_modele.html', ws=ws, m=m, versions=versions, mlmodel=mlmodel, signature=signature,
                           utilisations=utilisations)


# ------------------------------------------------------------------ points de terminaison
@bp.get('/ws/<g>/<w>/endpoints')
def page_endpoints(g, w):
    ws = ws_ou_404(g, w)
    eps = [dict(e, trafic_d=store.jl(e['trafic'], {}), deps=service.deploiements(ws, e['nom']))
           for e in service.endpoints(ws)]
    rafraichir = any(e['etat'] != 'Succeeded' or any(d['etat'] == 'Creating' for d in e['deps']) for e in eps)
    return render_template('ws_endpoints.html', ws=ws, eps=eps, rafraichir=rafraichir)


@bp.post('/ws/<g>/<w>/endpoints')
def ui_endpoint(g, w):
    ws = ws_ou_404(g, w)
    action(lambda: service.creer_endpoint(ws, {'name': request.form['nom'].strip(), 'auth_mode': 'key'}),
           'Point de terminaison créé.')
    return redirect(url_for('studio.page_endpoints', g=g, w=w))


@bp.get('/ws/<g>/<w>/endpoints/<n>')
def page_endpoint(g, w, n):
    ws = ws_ou_404(g, w)
    try:
        e = service.endpoint(ws, n)
    except ErreurPlateforme as err:
        flash(err.message, 'erreur')
        return redirect(url_for('studio.page_endpoints', g=g, w=w))
    onglet = request.args.get('onglet', 'details')
    deps = service.deploiements(ws, n)
    trafic = store.jl(e['trafic'], {})
    stats = service.statistiques(ws, n, 30) if onglet == 'surveillance' else {}
    graphes = {d: svg_barres(s['par_minute'], ['-%d' % (30 - i) if (30 - i) % 5 == 0 else '' for i in range(30)],
                             couleur='#2f6fde') for d, s in stats.items()}
    journal = {}
    if onglet == 'journaux':
        for d in deps:
            journal[d['nom']] = (service.journal_plateforme(ws, n, d['nom'], 80),
                                 service.journaux(ws, n, d['nom'], 60))
    try:
        modeles = espaces.modeles(ws)
    except Exception:
        modeles = []
    exemple = None
    for d in deps:
        if d['etat'] == 'Succeeded':
            p = service.dossier_dep(ws, n, d['nom']) / 'modele' / 'input_example.json'
            if p.is_file():
                try:
                    ex = json.loads(p.read_text(encoding='utf-8'))
                    exemple = {'input_data': {'columns': ex.get('columns'), 'data': ex.get('data')}}
                except ValueError:
                    pass
                break
    resultat = request.args.get('resultat')
    rafraichir = e['etat'] != 'Succeeded' or any(d['etat'] == 'Creating' for d in deps)
    return render_template('ws_endpoint.html', ws=ws, e=e, vue=service.vue_endpoint(ws, e), deps=deps, trafic=trafic,
                           onglet=onglet, stats=stats, graphes=graphes, journal=journal, modeles=modeles,
                           tailles=sorted(config.PRIX.items(), key=lambda kv: kv[1]), exemple=exemple, prix_par=config.PRIX,
                           requete=request.args.get('requete') or joli_json(exemple or {'input_data': {
                               'columns': [], 'data': [[]]}}),
                           resultat=resultat, rafraichir=rafraichir and onglet == 'details')


@bp.post('/ws/<g>/<w>/endpoints/<n>/<op>')
def ui_endpoint_op(g, w, n, op):
    ws = ws_ou_404(g, w)
    f = request.form
    if op == 'trafic':
        valeurs = {k[7:]: v for k, v in f.items() if k.startswith('trafic_')}
        action(lambda: service.maj_trafic(ws, n, valeurs), 'Répartition du trafic mise à jour.')
    elif op == 'supprimer':
        action(lambda: service.supprimer_endpoint(ws, n), 'Point de terminaison %s supprimé.' % n)
        return redirect(url_for('studio.page_endpoints', g=g, w=w))
    elif op == 'deployer':
        doc = {'name': f['nom'].strip(), 'endpoint_name': n, 'model': f['modele'], 'instance_type': f['taille'],
               'instance_count': int(f.get('instances') or 1)}
        action(lambda: service.creer_deploiement(ws, doc, bool(f.get('tout'))), 'Déploiement lancé.')
    elif op == 'supprimer-deploiement':
        action(lambda: service.supprimer_deploiement(ws, n, f['deploiement']), 'Déploiement supprimé.')
    elif op == 'cle':
        action(lambda: service.regenerer_cle(ws, n, f.get('type', 'primary')), 'Clé régénérée.')
    elif op == 'tester':
        e = service.endpoint(ws, n)
        entetes = {'Authorization': 'Bearer ' + e['cle1']}
        if f.get('deploiement'):
            entetes['azureml-model-deployment'] = f['deploiement']
        code, texte, rep = service.appeler(n, entetes, f.get('requete', '').encode('utf-8'))
        res = 'HTTP %d — déploiement %s\n%s' % (code, rep.get('azureml-model-deployment', '?'), texte)
        return redirect(url_for('studio.page_endpoint', g=g, w=w, n=n, onglet='tester', resultat=res,
                                requete=f.get('requete', '')))
    return redirect(url_for('studio.page_endpoint', g=g, w=w, n=n, onglet=f.get('onglet', 'details')))
