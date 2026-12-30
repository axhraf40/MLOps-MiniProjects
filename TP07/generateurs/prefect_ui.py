"""Captures de l'interface Prefect et lancement d'une execution depuis l'interface (Run > Quick run)."""
import sys, time
sys.path.insert(0, r'C:\mlops\tools')
from web import Navigateur
S = r'C:\mlops\shots\\'
DEP = '73771841-b774-467b-82d7-927549b822f3'
etape = sys.argv[1]
with Navigateur(1440, 900) as nav:
    if etape == 'runs':
        p = nav.ouvrir('http://127.0.0.1:4200/runs', attente=6)
        nav.capture(p, S + 'tp7_06_ui_runs.png')
        p = nav.ouvrir('http://127.0.0.1:4200/deployments', attente=6)
        nav.capture(p, S + 'tp7_07_ui_deployments.png')
    elif etape == 'quickrun':
        p = nav.ouvrir(f'http://127.0.0.1:4200/deployments/deployment/{DEP}', attente=6)
        nav.capture(p, S + 'tp7_08_ui_deployment.png')
        p.mouse.click(1336, 42); time.sleep(2)
        nav.capture(p, S + 'tp7_09_ui_menu_run.png')
        p.get_by_text('Quick run').first.click(); time.sleep(4)
        nav.capture(p, S + 'tp7_09_ui_quickrun.png')
        time.sleep(40)
        p = nav.ouvrir('http://127.0.0.1:4200/runs', attente=6)
        nav.capture(p, S + 'tp7_10_ui_runs_apres.png')
    elif etape == 'run':
        p = nav.ouvrir('http://127.0.0.1:4200/runs/flow-run/' + sys.argv[2], attente=8)
        nav.capture(p, S + sys.argv[3])
