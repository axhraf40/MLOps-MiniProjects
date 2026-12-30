"""Etape 7 du TP9 : page /docs, POST /predict, Try it out, dossier de Mme Benali, Execute."""
import sys, time, json
sys.path.insert(0, r'C:\mlops\tools')
from web import Navigateur

URL = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8010/docs'
OUT = sys.argv[2] if len(sys.argv) > 2 else r'C:\mlops\shots\tp9\tp9_07_docs.png'
corps = json.dumps({"montant": 1800, "anciennete": 30, "freq_24h": 4, "nuit": 1}, indent=2)

with Navigateur(1280, 1000) as nav:
    p = nav.ouvrir(URL, attente=3)
    p.locator('#operations-default-predict_predict_post button.opblock-summary-control').click()
    time.sleep(1)
    p.get_by_role('button', name='Try it out').click()
    time.sleep(1)
    zone = p.locator('textarea.body-param__text')
    zone.fill(corps)
    p.get_by_role('button', name='Execute').click()
    time.sleep(3)
    rep = p.locator('.responses-wrapper .live-responses-table .response-col_description pre').first.inner_text()
    print('reponse :', rep)
    p.locator('#operations-default-predict_predict_post').scroll_into_view_if_needed()
    p.evaluate("document.querySelector('#operations-default-predict_predict_post').scrollIntoView()")
    time.sleep(0.5)
    p.screenshot(path=OUT, full_page=True)
    print('capture :', OUT)
