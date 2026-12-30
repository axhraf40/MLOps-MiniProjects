import pandas as pd
df = pd.read_csv('data/transactions.csv')
df['montant'] = (df['montant'] * 1.3).round(2) # nouvelle collecte
df.to_csv('data/transactions.csv', index=False)
