import sys, h2o, pandas as pd
from h2o.automl import get_automl
from sklearn.model_selection import train_test_split
from sklearn.metrics import f1_score
h2o.init(url='http://127.0.0.1:54321', verbose=False)
projet = sys.argv[1] if len(sys.argv) > 1 else h2o.api('GET /99/Leaderboards')['leaderboards'][-1]['project_name'] # dernier projet du serveur
aml = get_automl(projet)
print('projet AutoML :', aml.project_name)
lb = aml.leaderboard.as_data_frame(use_multi_thread=False)
print(lb[['model_id', 'auc', 'logloss']].head(12).to_string(index=False))
df = pd.read_csv('data/transactions.csv')
tr, te = train_test_split(df, test_size=0.25, random_state=42)
pred = aml.leader.predict(h2o.get_frame('fraude_test')).as_data_frame()['predict'].astype(int)
print('modele retenu :', aml.leader.model_id, '| F1 test =', round(f1_score(te['fraude'], pred), 4))

