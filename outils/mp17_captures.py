"""Captures MLflow et console Flask pour le guide de soutenance du MP17 (services lancés par DEMO.ps1)."""
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, r'C:\mlops\tools')
from web import Navigateur

S = Path(r'C:\mlops\shots\mp17'); S.mkdir(parents=True, exist_ok=True)

with Navigateur(1440, 900) as nav:
    p = nav.ouvrir('http://127.0.0.1:5001/#/experiments', 4)
    p.get_by_text('fraude-carte').first.click(); time.sleep(4)
    nav.capture(p, str(S / 'mlflow_runs.png'))
    p.goto('http://127.0.0.1:5001/#/models/fraude-carte', wait_until='load'); time.sleep(4)
    nav.capture(p, str(S / 'mlflow_registre.png'))
    p = nav.ouvrir('http://127.0.0.1:5000/?exemple=9', 3)
    p.get_by_role('button').filter(has_text='Calculer le risque').first.click(); time.sleep(3)
    nav.capture(p, str(S / 'console_analyse.png'), pleine=True)
