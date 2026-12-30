"""Defi bonus : decoupage par molecule (GroupShuffleSplit) et mesure des quasi-doublons."""
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import f1_score
from variables import charger, preparer_tableau, VARIABLES, CIBLE
brut = charger('data/brut/ref-des-medicaments-cnops-2014.xlsx')
df = preparer_tableau(brut)
X, y, dci = df[VARIABLES], df[CIBLE], brut['DCI1'].str.upper().str.strip()
modele = lambda: GradientBoostingClassifier(n_estimators=300, max_depth=4, random_state=42)
# quasi-doublons : meme nom, meme presentation, meme prix, codes-barres differents
cle = brut[['NOM', 'PRESENTATION', 'PPV']].astype(str).agg('|'.join, axis=1)
print('lignes qui ont un quasi-doublon :', int(cle.duplicated(keep=False).sum()))
tr, te = train_test_split(df.index, test_size=0.25, random_state=42)
print('lignes de test dont un quasi-doublon est dans le train :', int(cle[te].isin(set(cle[tr])).sum()), '/', len(te))
m = modele().fit(X.loc[tr], y.loc[tr]); print('F1 decoupage aleatoire        :', round(f1_score(y.loc[te], m.predict(X.loc[te])), 4))
gss = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
itr, ite = next(gss.split(X, y, groups=dci))
m = modele().fit(X.iloc[itr], y.iloc[itr])
print('F1 decoupage par molecule (DCI):', round(f1_score(y.iloc[ite], m.predict(X.iloc[ite])), 4),
      f'({len(itr)} train / {len(ite)} test, aucune molecule commune)')
