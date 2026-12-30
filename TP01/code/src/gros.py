import pandas as pd
df = pd.read_csv('data/transactions.csv')
gros = pd.concat([df] * 400, ignore_index=True) # environ 2 millions de lignes
gros.to_csv('data/gros.csv', index=False)
