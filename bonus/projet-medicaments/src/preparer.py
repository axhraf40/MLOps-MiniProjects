"""Etape 1 : lit le XLSX brut, construit les variables, ecrit train.csv et test.csv."""
import os, yaml
from sklearn.model_selection import train_test_split
from variables import charger, preparer_tableau
P = yaml.safe_load(open('params.yaml'))
df = preparer_tableau(charger(P['donnees']['fichier']))
tr, te = train_test_split(df, test_size=P['preparation']['test_size'],
                          random_state=P['preparation']['random_state'])
os.makedirs('data/prepare', exist_ok=True)
tr.to_csv('data/prepare/train.csv', index=False)
te.to_csv('data/prepare/test.csv', index=False)
print('preparation :', len(tr), 'lignes train /', len(te), 'lignes test,', df.shape[1] - 1, 'variables')
