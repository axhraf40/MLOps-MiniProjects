"""Phase D : versions, alias, description, chargement par alias, promotion et retour arriere."""
import mlflow, pandas as pd
from mlflow import MlflowClient
NOM = 'medicament-generique'
mlflow.set_tracking_uri('http://127.0.0.1:5000')
c = MlflowClient()
versions = []
for v in c.search_model_versions(f"name='{NOM}'"):
    run = c.get_run(v.run_id)
    versions.append((int(v.version), run.data.metrics['f1'], run.data.params.get('n_estimators'), run.data.params.get('max_depth')))
versions.sort()
for v, f1, n, d in versions:
    print(f'version {v} : F1 {f1:.4f} (n_estimators={n}, max_depth={d})')
meilleure = max(versions, key=lambda t: (t[1], -t[0]))[0]
candidate = min(versions, key=lambda t: t[1])[0]
c.set_registered_model_alias(NOM, 'production', meilleure)
c.set_registered_model_alias(NOM, 'staging', candidate)
c.update_model_version(NOM, meilleure, description='Gradient boosting 300 arbres, F1 0.7775, valide le 04/11/2026')
print('production -> version', meilleure, '| staging -> version', candidate)

# un medicament du fichier : la ligne 0 du jeu de test
X = pd.read_csv('data/prepare/test.csv').drop(columns='generique').head(1).astype('float64')


def qui_repond():
    v = c.get_model_version_by_alias(NOM, 'production').version
    m = mlflow.pyfunc.load_model(f'models:/{NOM}@production') # ce code ne change jamais
    print(f'  production = version {v} -> prediction {m.predict(X).tolist()}')


print('etat initial :'); qui_repond()
c.set_registered_model_alias(NOM, 'production', candidate)
print('promotion de la candidate :'); qui_repond()
c.set_registered_model_alias(NOM, 'production', meilleure)
print('retour arriere :'); qui_repond()
