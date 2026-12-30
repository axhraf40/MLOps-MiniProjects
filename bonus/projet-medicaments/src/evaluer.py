"""Etape 3 : evalue models/model.pkl sur test.csv, ecrit metrics.json et la matrice de confusion."""
import os, json, joblib, pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.metrics import f1_score, precision_score, recall_score, ConfusionMatrixDisplay
te = pd.read_csv('data/prepare/test.csv')
X, y = te.drop(columns='generique'), te['generique']
pred = joblib.load('models/model.pkl').predict(X)
mets = {'f1': round(f1_score(y, pred), 4), 'precision': round(precision_score(y, pred), 4),
        'recall': round(recall_score(y, pred), 4)}
os.makedirs('reports', exist_ok=True)
json.dump(mets, open('reports/metrics.json', 'w'), indent=2)
ConfusionMatrixDisplay.from_predictions(y, pred, display_labels=['princeps (0)', 'generique (1)'])
plt.savefig('reports/confusion.png', dpi=110, bbox_inches='tight')
print('evaluation :', mets)
