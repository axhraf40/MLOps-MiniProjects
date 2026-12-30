"""Relit l'experience medicaments-exploration et affiche le tableau des runs."""
import mlflow
mlflow.set_tracking_uri('http://127.0.0.1:5000')
r = mlflow.search_runs(experiment_names=['medicaments-exploration'], order_by=['metrics.f1 DESC'])
r = r[['tags.mlflow.runName', 'params.famille', 'params.nb_variables', 'metrics.f1',
       'metrics.precision', 'metrics.recall', 'metrics.duree_entrainement_s']]
r.columns = ['run', 'famille', 'nb_var', 'F1', 'precision', 'rappel', 'duree_s']
print(r.round(4).to_string(index=False))
