import joblib, numpy as np, pandas as pd
from sklearn.metrics import confusion_matrix
COUT_FN, COUT_FP = 1000, 50 # fraude manquee / fausse alerte, en MAD
te = pd.read_csv('data/prepare/test.csv')
m = joblib.load('models/model.pkl')
proba = m.predict_proba(te.drop(columns='fraude'))[:, 1] # probabilite de fraude
def cout(seuil):
    tn, fp, fn, tp = confusion_matrix(te['fraude'], (proba >= seuil).astype(int)).ravel()
    return COUT_FN * fn + COUT_FP * fp, fn, fp
print('seuil 0.50 :', cout(0.50))
seuils = np.round(np.arange(0.05, 0.96, 0.01), 2) # de 0.05 a 0.95 par pas de 0.01
couts = {s: cout(s) for s in seuils}
best = min(couts, key=lambda s: couts[s][0])
c, fn, fp = couts[best]
print(f'meilleur seuil {best:.2f} : cout {c} MAD, {fn} fraudes manquees, {fp} fausses alertes')
print(f'economie : {cout(0.50)[0] - c} MAD sur les 1 250 transactions de test')
