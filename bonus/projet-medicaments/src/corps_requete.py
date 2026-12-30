"""Ecrit le corps JSON (format dataframe_split) pour deux medicaments reels du fichier :
ZADRYL (generique, ligne 4) et VIVALAN (princeps, ligne 3)."""
import json
from variables import charger, preparer_tableau, VARIABLES
brut = charger('data/brut/ref-des-medicaments-cnops-2014.xlsx')
df = preparer_tableau(brut)
lignes = df.loc[[4, 3], VARIABLES]
for i in (4, 3):
    print(brut.loc[i, 'NOM'], '|', brut.loc[i, 'DCI1'], '|', brut.loc[i, 'PRINCEPS_GENERIQUE'])
corps = {'dataframe_split': {'columns': VARIABLES, 'data': lignes.round(6).values.tolist()}}
json.dump(corps, open('reports/requete_valide.json', 'w'), indent=1)
# requete invalide : une colonne manque et une valeur est du texte
inv = {'dataframe_split': {'columns': VARIABLES[:-1], 'data': [[*lignes.iloc[0, :-2].tolist(), 'beaucoup']]}}
json.dump(inv, open('reports/requete_invalide.json', 'w'), indent=1)
print('corps ecrits dans reports/')
