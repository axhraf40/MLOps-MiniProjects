import yaml, numpy as np, pandas as pd, joblib
from sklearn.pipeline import make_pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import FunctionTransformer, StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
p = yaml.safe_load(open('params.yaml'))['entrainement']
tr = pd.read_csv('data/prepare/train.csv')
X, y = tr.drop(columns='fraude'), tr['fraude']
if p.get('algo', 'rf') == 'logreg':
    # la regle du TP 1 est lineaire en log10(montant) : on donne cette variable au modele
    log_montant = ColumnTransformer([('log', FunctionTransformer(np.log10), ['montant'])],
                                    remainder='passthrough')
    m = make_pipeline(log_montant, StandardScaler(), LogisticRegression(C=p.get('C', 1.0), max_iter=1000))
else:
    m = RandomForestClassifier(n_estimators=p['n_estimators'], max_depth=p['max_depth'], random_state=42)
m.fit(X, y)
joblib.dump(m, 'models/model.pkl')
print('entrainement :', p.get('algo', 'rf'), '-> models/model.pkl')
