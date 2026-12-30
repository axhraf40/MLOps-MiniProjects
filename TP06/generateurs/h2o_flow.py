"""Captures de H2O Flow (interface web d'H2O-3) pour le TP6."""
import sys, time
sys.path.insert(0, r'C:\mlops\tools')
from web import Navigateur

PROJET = 'AutoML_1_20261104_184002@@fraude'
S = r'C:\mlops\shots\\'


def cellule(p, commande, attente=6):
    ed = p.locator('textarea').last
    ed.click()
    ed.fill(commande)
    time.sleep(0.5)
    ed.press('Control+Enter')
    time.sleep(attente)


with Navigateur(1440, 1000) as nav:
    p = nav.ouvrir('http://127.0.0.1:54321/flow/index.html', attente=6)
    if '--modele' not in sys.argv:
        cellule(p, f'getLeaderboard "{PROJET}"', 8)
    # fiche du meilleur modele simple (GBM_1)
    cellule(p, 'getModel "GBM_1_AutoML_1_20261104_184002"', 8)
    nav.capture(p, S + 'tp6_07_flow_modele.png')
    for titre in ('VARIABLE IMPORTANCES', 'TRAINING METRICS - CONFUSION MATRIX', 'CROSS VALIDATION METRICS - CONFUSION MATRIX'):
        loc = p.get_by_text(titre, exact=False).last
        try:
            loc.scroll_into_view_if_needed(timeout=5000); time.sleep(1.5)
            nom = {'VARIABLE IMPORTANCES': 'tp6_08_flow_importances.png',
                   'TRAINING METRICS - CONFUSION MATRIX': 'tp6_09_flow_cm_train.png',
                   'CROSS VALIDATION METRICS - CONFUSION MATRIX': 'tp6_10_flow_cm_cv.png'}[titre]
            nav.capture(p, S + nom)
        except Exception as e:
            print('introuvable :', titre, e)

