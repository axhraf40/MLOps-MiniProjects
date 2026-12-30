import sys, pandas as pd
fichier = sys.argv[1] if len(sys.argv) > 1 else 'data/brut/ref-des-medicaments-cnops-2014.xlsx'
df = pd.read_excel(fichier, engine='openpyxl')
print('dimensions :', df.shape[0], 'lignes,', df.shape[1], 'colonnes')
print('colonnes :', list(df.columns))
print('\nvaleurs manquantes par colonne :'); print(df.isna().sum().to_string())
print('\ncible PRINCEPS_GENERIQUE :'); print(df['PRINCEPS_GENERIQUE'].value_counts().to_string())
print('\ntaux de remboursement :'); print(df['TAUX_REMBOURSEMENT'].value_counts().to_string())
print('\nprix public (PPV) :'); print(df['PPV'].describe().round(2).to_string())
print('mediane PPV :', df['PPV'].median())
print('\nmolecules (DCI1) differentes :', df['DCI1'].nunique())
print('dosages non numeriques :', int(pd.to_numeric(df['DOSAGE1'].astype(str).str.replace(',', '.'), errors='coerce').isna().sum() - df['DOSAGE1'].isna().sum()))
print('PPV nuls :', int((df['PPV'] == 0).sum()), '| PH nuls :', int((df['PH'] == 0).sum()))
