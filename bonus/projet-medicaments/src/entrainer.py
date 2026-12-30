"""Etape 2 : lit train.csv, entraine l'algorithme choisi dans params.yaml, ecrit models/model.pkl."""
import os, yaml, joblib, pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import GradientBoostingClassifier
P = yaml.safe_load(open('params.yaml'))['entrainement']
algo = os.environ.get('ALGO') or P['algo'] # ALGO : choix passe par mlflow run -P algo=...
h = P[algo]
if algo == 'gradient_boosting':
    m = GradientBoostingClassifier(n_estimators=h['n_estimators'], learning_rate=h['learning_rate'],
                                   max_depth=h['max_depth'], random_state=42)
elif algo == 'logistic_regression':
    m = make_pipeline(StandardScaler(), LogisticRegression(C=h['C'], max_iter=2000))
else:
    raise SystemExit(f'algorithme inconnu : {algo}')
tr = pd.read_csv('data/prepare/train.csv')
m.fit(tr.drop(columns='generique'), tr['generique'])
os.makedirs('models', exist_ok=True)
joblib.dump(m, 'models/model.pkl')
print('entrainement :', algo, '-> models/model.pkl')
