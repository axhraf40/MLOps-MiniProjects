"""Ajoute le controle d'explicabilite au flux de reentrainement du TP 7, et agrandit la capture Orange."""
p = r'C:\mlops\tp-mlops\flow_mlops.py'
s = open(p, encoding='utf-8').read()
if 'flow_xai' not in s:
    s = s.replace("import json, subprocess, yaml\n", "import json, subprocess, sys, yaml\n")
    s = s.replace("from prefect import flow, task, get_run_logger\n",
                  "from prefect import flow, task, get_run_logger\nsys.path.insert(0, 'src')\nfrom flow_xai import expliquer, controler\n")
    s = s.replace("    valider(mets)\n    notifier(mets)\n",
                  "    valider(mets)\n    controler(expliquer('models/model.pkl', 'data/transactions.csv')) # garde-fou du TP 8\n    notifier(mets)\n")
    open(p, 'w', encoding='utf-8', newline='\n').write(s)
p = r'C:\mlops\tools\orange_tp8.py'
s = open(p, encoding='utf-8').read().replace("'tp8_14_orange_benali.png', 1000, 420", "'tp8_14_orange_benali.png', 1000, 720")
open(p, 'w', encoding='utf-8').write(s)
print('ok')
