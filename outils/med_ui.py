"""Captures MLflow du projet medicaments."""
import sys, json, time, urllib.parse
sys.path.insert(0, r'C:\mlops\tools')
import mlflow
from web import Navigateur
from PIL import Image
mlflow.set_tracking_uri('http://127.0.0.1:5000')
S = 'C:/mlops/shots/'


def cadrer(f):
    im = Image.open(f).convert('RGB')
    if im.width > 1100 and all(225 <= c <= 250 for c in im.getpixel((1068, 400))):
        im.crop((0, 0, 1066, im.height)).save(f)


def fermer(p):
    try:
        if p.get_by_text('MLflow Assistant', exact=True).first.is_visible(timeout=1000):
            p.mouse.click(1404, 36); time.sleep(1.5)
    except Exception:
        pass


exp = mlflow.get_experiment_by_name('medicaments-exploration')
r = mlflow.search_runs([exp.experiment_id], filter_string="params.jeu_variables = 'toutes'", order_by=['metrics.f1 DESC'])
ids = r.run_id.tolist()
q = 'runs=' + urllib.parse.quote(json.dumps(ids)) + '&experiments=' + urllib.parse.quote(json.dumps([exp.experiment_id]))
with Navigateur(2000, 1000) as nav:
    # tableau comparatif des 8 algorithmes (metriques)
    p = nav.ouvrir('http://127.0.0.1:5000/#/compare-runs?' + q, attente=7); fermer(p)
    p.get_by_text('Visualizations', exact=True).first.click(); time.sleep(1)
    p.get_by_text('Parameters', exact=True).first.click(); time.sleep(1)
    fermer(p)
    f = S + 'med_13_ui_comparaison.png'; nav.capture(p, f)
    # vue graphique de l'experience
    p = nav.ouvrir(f'http://127.0.0.1:5000/#/experiments/{exp.experiment_id}/runs?compareRunsMode=CHART', attente=8); fermer(p)
    boite = p.get_by_placeholder('metrics.rmse < 1 and params.model = "tree"').first
    boite.fill("params.jeu_variables = 'toutes'"); boite.press('Enter'); time.sleep(5); fermer(p)
    f = S + 'med_14_ui_graphiques.png'; nav.capture(p, f)
    # tableau des runs d'exploration
    p = nav.ouvrir(f'http://127.0.0.1:5000/#/experiments/{exp.experiment_id}/runs', attente=7); fermer(p)
    f = S + 'med_15_ui_runs_exploration.png'; nav.capture(p, f)
