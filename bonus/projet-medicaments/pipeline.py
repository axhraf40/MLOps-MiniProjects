"""Enchaine les trois etapes dans un run parent MLflow et applique la regle de validation."""
import os, sys, json, subprocess, yaml, joblib, pandas as pd, mlflow, mlflow.sklearn
P = yaml.safe_load(open('params.yaml'))
algo = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != 'params' else P['entrainement']['algo']
os.environ['ALGO'] = algo
mlflow.set_tracking_uri(os.environ.get('MLFLOW_TRACKING_URI', 'http://127.0.0.1:5000'))
mlflow.set_experiment(P['mlflow']['experience'])
with mlflow.start_run(run_name=f'pipeline-{algo}'):
    for etape in ['preparer', 'entrainer', 'evaluer']:
        with mlflow.start_run(run_name=etape, nested=True):
            subprocess.run([sys.executable, f'src/{etape}.py'], check=True)
    mets = json.load(open('reports/metrics.json'))
    # la cle 'algo' est deja prise par le parametre du MLproject : on journalise 'algorithme'
    mlflow.log_params({'algorithme': algo, **P['preparation'], **P['entrainement'][algo],
                       'seuil_f1': P['validation']['seuil_f1']})
    mlflow.log_metrics(mets)
    mlflow.log_artifact('reports/confusion.png')
    mlflow.set_tags({'jeu_de_donnees': 'referentiel des medicaments CNOPS 2014', 'source': 'data.gov.ma'})
    seuil = P['validation']['seuil_f1']
    if mets['f1'] >= seuil:
        exemple = pd.read_csv('data/prepare/test.csv').drop(columns='generique').head(3).astype('float64')
        mlflow.sklearn.log_model(joblib.load('models/model.pkl'), name='model', input_example=exemple,
                                 registered_model_name=P['mlflow']['modele'],
                                 skops_trusted_types=['sklearn.tree._tree.Tree']) # arbres du boosting
        mlflow.set_tag('statut', 'accepte')
        print(f"modele accepte (F1 {mets['f1']} >= {seuil}) et enregistre")
    else:
        mlflow.set_tag('statut', 'refuse')
        print(f"modele refuse : F1 {mets['f1']} < seuil {seuil}")
        sys.exit(1)



