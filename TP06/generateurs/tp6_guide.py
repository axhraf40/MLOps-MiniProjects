import sys; sys.path.insert(0, r'C:\mlops\tools'); sys.path.insert(0, r'C:\mlops\rapports')
from rapport import construire
from md_guide import ecrire_md
OUT = r'C:\Users\achra\Music\DEPLOIMENT D APP INTELLIGENTES\TP06-guide-de-lancement.docx'
MD = r'C:\mlops\verif\repo\TP06\README.md'
ACT = "cd C:\\mlops\\tp-mlops\nSet-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned\n.venv\\Scripts\\Activate.ps1\n$env:PYTHONIOENCODING = 'utf-8'"

blocs = [
('titre', ['TP 6 : guide de lancement',
           'Créer et déployer un modèle AutoML : H2O et FLAML',
           'Date : 30 décembre 2026',
           'Dossier : C:\\mlops\\tp-mlops']),

('h1', '1. Ce qui est déjà en place'),
('liste', ["H2O-3 3.46.0.12 et FLAML 2.7.0 dans C:\\mlops\\tp-mlops\\.venv.",
           "JDK Temurin 17.0.21 décompressé dans C:\\mlops\\jdk\\jdk-17.0.21+9 : H2O 3.46 refuse Java 21, qui est la version par défaut du poste.",
           "Scripts : src\\h2o_automl.py, src\\h2o_resultats.py, src\\flaml_automl.py, src\\promouvoir.py, src\\client.py.",
           "Registre MLflow : fraude-h2o et fraude-flaml, chacun en version 2 avec l'alias production (versions créées le 30/12/2026)."]),
('p', "Ports : 5000 (MLflow), 54321 (H2O et H2O Flow), 8100 (service H2O), 8101 (service FLAML). Il faut cinq terminaux ; chacun commence par les lignes du terminal de travail ci-dessous."),
('code', ACT),

('h1', '2. Terminal 1 : MLflow'),
('code', "mlflow server --host 127.0.0.1 --port 5000 --backend-store-uri sqlite:///mlflow.db --default-artifact-root ./mlartifacts"),

('h1', '3. Terminal 2 : la plateforme H2O avec Java 17'),
('code', "$env:PATH = \"C:\\mlops\\jdk\\jdk-17.0.21+9\\bin;\" + $env:PATH\njava -version                                   # doit afficher 17.0.21\n$JAR = (python -c \"import h2o, os; print(os.path.dirname(h2o.__file__))\") + \"\\backend\\bin\\h2o.jar\"\njava -jar $JAR -port 54321 -ip 127.0.0.1"),
('p', "Attendre la ligne « Open H2O Flow in your web browser: http://127.0.0.1:54321 » (5 à 10 s)."),

('h1', '4. Terminal 3 : recherche AutoML et enregistrement'),
('code', "python src/h2o_automl.py            # 2 min, cree la version suivante de fraude-h2o\npython src/h2o_resultats.py         # relit le dernier projet AutoML du serveur\npython src/flaml_automl.py          # 40 s, cree la version suivante de fraude-flaml\npython src/promouvoir.py fraude-h2o\npython src/promouvoir.py fraude-flaml"),
('table', [['Étape', 'Résultat du 30/12/2026'],
           ['Leader H2O', 'StackedEnsemble_AllModels, AUC 0.986956, F1 test 0.8613'],
           ['Meilleur modèle simple', 'GBM_1, AUC 0.985608'],
           ['Classement', '12 modèles : 2 Stacked Ensembles, 7 GBM, GLM, XRT, DRF ; aucun XGBoost (« XGBoost is not available » sous Windows)'],
           ['FLAML 25 essais, graine 42', 'lgbm, F1 test 0.8359, models\\model_flaml.pkl de 44 Ko'],
           ['promouvoir.py', 'fraude-h2o : version 2 promue ; fraude-flaml : version 2 promue']]),
('p', "H2O Flow : ouvrir http://127.0.0.1:54321, menu Model, List all models ; le nom du projet affiché par h2o_resultats.py (AutoML_1_AAAAMMJJ_HHMMSS) permet de retrouver le classement."),

('h1', '5. Terminaux 4 et 5 : les deux services'),
('code', "# terminal 4 : service H2O\n$env:MLFLOW_TRACKING_URI = 'http://127.0.0.1:5000'\nmlflow models serve -m 'models:/fraude-h2o@production' -p 8100 -h 127.0.0.1 --env-manager local\n# terminal 5 : service FLAML\n$env:MLFLOW_TRACKING_URI = 'http://127.0.0.1:5000'\nmlflow models serve -m 'models:/fraude-flaml@production' -p 8101 -h 127.0.0.1 --env-manager local"),
('p', "Attendre « Uvicorn running » (environ 30 s), puis dans le terminal 3 :"),
('code', "python src/client.py 8100\npython src/client.py 8101"),
('table', [['Service', 'Réponse', 'Médiane', 'p95'],
           ['8100 (H2O)', "predict 1, p1 = 0.999993", '464 à 478 ms', '581 à 613 ms'],
           ['8101 (FLAML)', '[1]', '10.7 à 10.8 ms', '11 à 19 ms']]),
('p', "La latence H2O dépend beaucoup de la charge du poste : 49 à 52 ms le 4 novembre, 464 à 478 ms le 30 décembre avec d'autres programmes actifs. L'ordre reste le même : FLAML est 5 à 45 fois plus rapide."),

('h1', '6. Panne contrôlée (étape 7)'),
('p', "Ctrl+C dans le terminal 2, relancer la commande java -jar, puis :"),
('code', "python src/client.py 8100"),
('p', "Résultat attendu : HTTP 400 avec « Object 'StackedEnsemble_AllModels_1_AutoML_1_..._...' not found in function: predict for argument: model ». Le port 8101 répond toujours [1]. Ctrl+C puis relance de la commande du terminal 4 : le port 8100 répond de nouveau predict 1, p1 = 0.999993."),

('h1', '7. Tout arrêter'),
('liste', ["Ctrl+C dans les terminaux 4 et 5 (services), puis 2 (H2O), puis 1 (MLflow).",
           "Le classement AutoML vit dans la mémoire d'H2O : il disparaît à l'arrêt. Le relancer avec python src/h2o_automl.py crée une nouvelle version de fraude-h2o."]),

('h1', '8. Problèmes rencontrés sur ce poste'),
('table', [['Symptôme', 'Cause', 'Solution'],
           ['H2O refuse de démarrer (« Only Java versions 8-17 are supported »)', 'Java 21 par défaut', 'mettre C:\\mlops\\jdk\\jdk-17.0.21+9\\bin en tête de PATH (section 3)'],
           ["mlflow models serve : « No module named 'mlflow' » puis « returned non zero return code »", "le venv n'est pas activé : mlflow lance un autre uvicorn trouvé dans le PATH", 'activer .venv avant mlflow models serve'],
           ['h2o_resultats.py : projet introuvable', "l'ancien script cherchait le projet du 4 novembre", 'corrigé : il prend le dernier projet du serveur, ou celui passé en argument'],
           ['HTTP 400 « Object ... not found » sur 8100', "le serveur H2O a redémarré", 'relancer le service du terminal 4'],
           ['Pas de XGBoost dans le classement', 'H2O ne le fournit pas sous Windows', 'normal'],
           ['Message MLflow « Found the following environment variables ... API_KEY »', 'MLflow liste les noms de variables d\'environnement du poste', "seuls les noms sont enregistrés ; $env:MLFLOW_RECORD_ENV_VARS_IN_MODEL_LOGGING = 'false' le supprime"]]),
]

VERIF = [
 "Relancé le 30 décembre 2026 avec MLflow sur le port 5102 et H2O sur 54321 (Java 17 de C:\\mlops\\jdk).",
 "- h2o_automl.py : leader StackedEnsemble_AllModels, AUC 0.986956, F1 0.8613, comme le compte rendu. fraude-h2o version 2.",
 "- flaml_automl.py : lgbm, F1 0.8359, identique. fraude-flaml version 2. Les deux versions promues en production.",
 "- client.py : 8100 répond predict 1, p1 0.999993, médiane 464 à 478 ms (plus lent que le 4 novembre, charge du poste) ; 8101 répond [1], médiane 10.7 ms.",
 "- Panne : après redémarrage d'H2O, 8100 renvoie HTTP 400 « Object 'StackedEnsemble_AllModels_1_AutoML_1_20261230_214134' not found » ; 8101 répond ; après relance du service, 8100 répond de nouveau.",
 "- Corrections : h2o_automl.py, flaml_automl.py et promouvoir.py lisent MLFLOW_TRACKING_URI (5000 par défaut) ; h2o_resultats.py ne dépend plus d'un nom de projet daté.",
]

if __name__ == '__main__':
    construire(blocs, OUT)
    ecrire_md(blocs, MD, VERIF)
