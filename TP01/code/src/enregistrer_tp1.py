import mlflow
from mlflow import MlflowClient
mlflow.set_tracking_uri('http://127.0.0.1:5000')
exp = mlflow.get_experiment_by_name('tp1-decouverte')
best = mlflow.search_runs([exp.experiment_id], order_by=['metrics.f1_test DESC']).iloc[0]
RUN_ID = best.run_id # execution de meilleur F1, lue dans l'interface
print('meilleure execution :', best['tags.mlflow.runName'], RUN_ID, 'F1', round(best['metrics.f1_test'], 4))
mv = mlflow.register_model(f'runs:/{RUN_ID}/model', 'fraude-tp1')
MlflowClient().set_registered_model_alias('fraude-tp1', 'production', mv.version)
print('version', mv.version, 'promue en production')
