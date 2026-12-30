"""Construit les deux flux Node-RED du TP7 (memes noeuds et reglages que la fiche)
et les deploie par l'API d'administration de Node-RED (POST /flows)."""
import json, requests

DEP = '73771841-b774-467b-82d7-927549b822f3'
LOG = r'C:\mlops\tp-mlops\reports\alertes.log'
f1, f2 = 'tab_reentrainer', 'tab_surveiller'
flux = [
    {'id': f1, 'type': 'tab', 'label': "Réentraîner d'un clic"},
    {'id': 'inj1', 'type': 'inject', 'z': f1, 'name': 'Lancer le réentraînement', 'props': [{'p': 'payload'}],
     'repeat': '', 'once': False, 'payload': '{}', 'payloadType': 'json', 'x': 170, 'y': 100, 'wires': [['http1']]},
    {'id': 'http1', 'type': 'http request', 'z': f1, 'name': 'Prefect : créer une exécution', 'method': 'POST',
     'ret': 'obj', 'url': f'http://127.0.0.1:4200/api/deployments/{DEP}/create_flow_run',
     'x': 420, 'y': 100, 'wires': [['chg1']]},
    {'id': 'chg1', 'type': 'change', 'z': f1, 'name': 'Résumé',
     'rules': [{'t': 'set', 'p': 'payload', 'pt': 'msg', 'to': "'Exécution ' & payload.name & ' créée, état : ' & payload.state.name", 'tot': 'jsonata'}],
     'x': 630, 'y': 100, 'wires': [['dbg1']]},
    {'id': 'dbg1', 'type': 'debug', 'z': f1, 'name': 'Réponse de Prefect', 'active': True, 'tosidebar': True,
     'complete': 'payload', 'statusVal': 'payload', 'statusType': 'auto', 'x': 820, 'y': 100, 'wires': []},

    {'id': f2, 'type': 'tab', 'label': 'Surveiller le modèle'},
    {'id': 'inj2', 'type': 'inject', 'z': f2, 'name': 'Toutes les 10 s', 'props': [{'p': 'payload'}],
     'repeat': '10', 'once': True, 'onceDelay': '1',
     'payload': '{"dataframe_records":[{"montant":8500.0,"anciennete":3,"freq_24h":9,"nuit":1}]}', 'payloadType': 'json',
     'x': 140, 'y': 100, 'wires': [['http2']]},
    {'id': 'http2', 'type': 'http request', 'z': f2, 'name': 'Modèle : /invocations', 'method': 'POST', 'ret': 'obj',
     'url': 'http://127.0.0.1:8101/invocations', 'x': 350, 'y': 100, 'wires': [['sw2']]},
    {'id': 'sw2', 'type': 'switch', 'z': f2, 'name': 'Fraude prédite ?', 'property': 'payload.predictions[0]', 'propertyType': 'msg',
     'rules': [{'t': 'eq', 'v': '1', 'vt': 'num'}, {'t': 'eq', 'v': '0', 'vt': 'num'}], 'checkall': 'true', 'outputs': 2,
     'x': 560, 'y': 100, 'wires': [['chg2'], ['dbgok']]},
    {'id': 'chg2', 'type': 'change', 'z': f2, 'name': "Message d'alerte",
     'rules': [{'t': 'set', 'p': 'payload', 'pt': 'msg', 'to': 'Transaction suspecte : 8500 MAD la nuit', 'tot': 'str'}],
     'x': 770, 'y': 80, 'wires': [['dbgfr']]},
    {'id': 'dbgfr', 'type': 'debug', 'z': f2, 'name': 'Alerte fraude', 'active': True, 'tosidebar': True,
     'complete': 'payload', 'statusVal': 'payload', 'statusType': 'auto', 'x': 970, 'y': 80, 'wires': []},
    {'id': 'dbgok', 'type': 'debug', 'z': f2, 'name': 'Transaction normale', 'active': True, 'tosidebar': True,
     'complete': 'payload', 'x': 780, 'y': 140, 'wires': []},
    {'id': 'catch2', 'type': 'catch', 'z': f2, 'name': "Erreur d'appel", 'scope': ['http2'], 'uncaught': False,
     'x': 140, 'y': 240, 'wires': [['chg3']]},
    {'id': 'chg3', 'type': 'change', 'z': f2, 'name': "Horodater l'incident",
     'rules': [{'t': 'set', 'p': 'payload', 'pt': 'msg', 'to': "$now() & ' ALERTE service du modele indisponible : ' & error.message", 'tot': 'jsonata'}],
     'x': 360, 'y': 240, 'wires': [['dbgsvc', 'file2']]},
    {'id': 'dbgsvc', 'type': 'debug', 'z': f2, 'name': 'Alerte service', 'active': True, 'tosidebar': True,
     'complete': 'payload', 'statusVal': 'payload', 'statusType': 'auto', 'x': 590, 'y': 220, 'wires': []},
    {'id': 'file2', 'type': 'file', 'z': f2, 'name': 'reports/alertes.log', 'filename': LOG, 'filenameType': 'str',
     'appendNewline': True, 'createDir': True, 'overwriteFile': 'false', 'encoding': 'none', 'x': 600, 'y': 280, 'wires': []},
]
r = requests.post('http://127.0.0.1:1880/flows', json=flux, headers={'Node-RED-Deployment-Type': 'full'})
print('deploiement Node-RED :', r.status_code, r.text[:200])
json.dump(flux, open(r'C:\mlops\tools\nodered_flux_source.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
