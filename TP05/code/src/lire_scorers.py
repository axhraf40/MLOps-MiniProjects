"""Lit les sorties des trois Scorers KNIME (classeurs ecrits par les noeuds Excel Writer)."""
import pandas as pd
for nom, f in [('Logistic Regression', 'logreg'), ('Random Forest', 'random_forest'), ('Gradient Boosted Trees', 'gbt')]:
    c = pd.read_excel(f'reports/knime/{f}.xlsx', sheet_name='confusion', index_col=0)
    s = pd.read_excel(f'reports/knime/{f}.xlsx', sheet_name='statistiques', index_col=0)
    print(f'--- {nom} : confusion (lignes = reel, total {int(c.values.sum())})')
    print(c.to_string())
    l = s.loc[1] if 1 in s.index else s.loc['1']
    print(f"classe 1 : F-measure {l['F-measure']:.4f} | precision {l['Precision']:.4f} | recall {l['Recall']:.4f}")
