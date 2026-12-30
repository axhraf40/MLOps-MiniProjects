from mlflow import MlflowClient
import mlflow; mlflow.set_tracking_uri('http://127.0.0.1:5000')
c = MlflowClient()
for v0 in c.search_model_versions("name='fraude-tp1'"):
    v = c.get_model_version('fraude-tp1', v0.version)
    run = c.get_run(v.run_id)
    print('fraude-tp1 version', v.version, '| run', run.info.run_name, v.run_id, '| aliases', v.aliases)
