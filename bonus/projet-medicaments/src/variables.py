"""Transformation unique du tableau brut CNOPS en tableau numerique.
Utilisee par la comparaison (phase B) et par le pipeline (phase C)."""
import numpy as np
import pandas as pd

VARIABLES = ['ppv', 'ph', 'prix_br', 'taux_remb', 'dosage', 'dosage_manquant', 'ph_nul',
             'ratio_ph_ppv', 'log_ppv', 'nb_noms_dci', 'rang_prix_dci', 'ratio_prix_max_dci']
CIBLE = 'generique'


def preparer_tableau(brut: pd.DataFrame) -> pd.DataFrame:
    df = pd.DataFrame(index=brut.index)
    # prix : PPV et PH peuvent valoir 0 ; on garde la valeur et on signale PH nul
    df['ppv'] = brut['PPV'].astype(float)
    df['ph'] = brut['PH'].astype(float)
    df['prix_br'] = brut['PRIX_BR'].astype(float)
    # taux ecrit en texte « 70% » -> 0.70
    df['taux_remb'] = brut['TAUX_REMBOURSEMENT'].str.rstrip('%').astype(float) / 100
    # dosage : texte parfois non numerique (« 1/2 », « 500+125 »...) -> NaN, puis mediane + indicateur
    dose = pd.to_numeric(brut['DOSAGE1'].astype(str).str.replace(',', '.'), errors='coerce')
    df['dosage_manquant'] = dose.isna().astype(float)
    df['dosage'] = dose.fillna(dose.median())
    df['ph_nul'] = (df['ph'] == 0).astype(float)
    # division protegee : PPV nul -> ratio 0
    df['ratio_ph_ppv'] = np.where(df['ppv'] > 0, df['ph'] / df['ppv'].where(df['ppv'] > 0, 1), 0.0)
    df['log_ppv'] = np.log1p(df['ppv'])
    # variables construites par molecule (DCI) : un generique n'existe que si d'autres
    # laboratoires vendent la meme molecule, et il est en general moins cher que le princeps
    dci = brut['DCI1'].str.strip().str.upper()
    df['nb_noms_dci'] = brut.groupby(dci)['NOM'].transform('nunique').astype(float)
    df['rang_prix_dci'] = df.groupby(dci)['ppv'].rank(pct=True)
    max_dci = df.groupby(dci)['ppv'].transform('max')
    df['ratio_prix_max_dci'] = np.where(max_dci > 0, df['ppv'] / max_dci.where(max_dci > 0, 1), 0.0)
    df[CIBLE] = (brut['PRINCEPS_GENERIQUE'].str.strip().str.upper() == 'G').astype(int)
    return df[VARIABLES + [CIBLE]].astype({v: 'float64' for v in VARIABLES})


def charger(fichier):
    return pd.read_excel(fichier, engine='openpyxl')
