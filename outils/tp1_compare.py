import sys, json, urllib.parse, time
sys.path.insert(0, r'C:\mlops\tools')
from web import Navigateur
ids = ["0ab3ca45170d45658f5ff546e6225706","b7c0cf90ad244b229414fcab2f1fb2e2","c1741e48770646e2ab4d14ad5a0f0998","5e9a6bdc8d9e4d61b4b5c88391f437aa","0e2a623adc874afdac84e6f8fa3a620d"]
q = 'runs=' + urllib.parse.quote(json.dumps(ids)) + '&experiments=' + urllib.parse.quote(json.dumps(["1"]))
with Navigateur(1440, 1000) as nav:
    p = nav.ouvrir('http://127.0.0.1:5000/#/compare-runs?' + q, attente=5)
    p.mouse.click(1404, 36); time.sleep(1.5)          # ferme l'assistant
    p.get_by_text('Visualizations', exact=True).first.click(); time.sleep(1)
    p.get_by_text('Parameters', exact=True).first.click(); time.sleep(1)
    nav.capture(p, r'C:\mlops\shots\tp1_11_ui_compare.png')
