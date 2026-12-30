import sys; sys.path.insert(0, r'C:\mlops\tools')
from rapport import construire
S = r'C:\mlops\shots\\'
OUT = r'C:\Users\achra\Music\DEPLOIMENT D APP INTELLIGENTES\TP01-compte-rendu.docx'

blocs = [
('titre', ['TP 1 : Découvrir la boîte à outils MLOps',
           "Déploiement d'applications intelligentes, partie 2",
           'Compte rendu',
           'Binôme : à compléter',
           'Date : 4 novembre 2026',
           'Poste : Windows 11 Famille, machine « H », session « achra »',
           'Python 3.11.16, MLflow 3.18.0, DVC 3.67.1, scikit-learn 1.9.1, pandas 3.1.1']),

('h1', '1. Objectif et environnement'),
('p', "Ce TP installe la chaîne d'outils du module et fait passer un modèle de détection de fraude par les trois fonctions d'une boîte à outils MLOps : "
      "le suivi des exécutions (MLflow Tracking), le registre de modèles (MLflow Model Registry) et l'automatisation (un script PowerShell qui rejoue tout). "
      "DVC est utilisé une première fois à l'étape 7."),
('p', "Le projet est dans C:\\mlops\\tp-mlops. J'ai choisi un chemin sans espace parce que le dossier du cours (« DEPLOIMENT D APP INTELLIGENTES ») en contient, "
      "et MLflow écrit les chemins d'artefacts sous forme d'URI file:///, où un espace devient %20. Toutes les captures de terminal sont des fenêtres Windows PowerShell réelles ; "
      "le titre de la fenêtre montre l'utilisateur et la machine (achra@H)."),
('img', S + 'tp1_01_install.png', "Versions installées dans l'environnement virtuel, puis génération du jeu de données (étape 1).", 15),
('p', "Le jeu synthétique compte 5 000 transactions dont 568 fraudes, exactement le chiffre de l'énoncé : la graine 7 rend le tirage identique sur tous les postes."),

('h1', '2. Serveur de suivi MLflow (étape 2)'),
('code', "mlflow server --host 127.0.0.1 --port 5000 `\n  --backend-store-uri sqlite:///mlflow.db `\n  --default-artifact-root ./mlartifacts"),
('img', S + 'tp1_02_server.png', 'Démarrage du serveur MLflow 3.18 sur le port 5000 avec une base SQLite.', 16),
('p', "Le serveur répond sur http://127.0.0.1:5000. MLflow 3.18 affiche un avertissement sur les « jobs » : cette fonction n'existe pas sous Windows et n'est pas utilisée dans le TP. "
      "Pendant tout le TP le serveur tourne en arrière-plan sur la même base mlflow.db, qui sert aussi aux TP 2 à 7."),

('h1', '3. Entraînements journalisés et comparaison (étapes 3 et 4)'),
('p', "Le script src/train.py entraîne une forêt aléatoire et active mlflow.sklearn.autolog(), qui enregistre seul les hyperparamètres, les métriques d'entraînement et le modèle. "
      "J'ajoute la métrique f1_test, calculée sur les 25 % de test, qui sert à comparer les exécutions."),
('code', "python src/train.py 200 8\nforeach ($p in '100 4', '200 8', '300 12', '500 16', '600 24') {\n  $a = $p -split ' '; python src/train.py $a[0] $a[1]\n}"),
('img', S + 'tp1_03_train.png', 'Première exécution rf-200-8 puis la série de cinq exécutions.', 16),
('p', "Les F1 obtenus sont identiques à ceux de l'énoncé au dix-millième près : 0,6634 ; 0,8549 ; 0,8636 ; 0,8669 ; 0,8636. "
      "Chaque exécution affiche un avertissement sur le format pickle : autolog enregistre le modèle avec cloudpickle, que scikit-learn déconseille pour des fichiers de provenance inconnue."),
('table', [['Exécution', 'n_estimators', 'max_depth', 'F1 test', 'Durée (UI)'],
           ['rf-100-4', '100', '4', '0,6634', '13,9 s'],
           ['rf-200-8', '200', '8', '0,8549', '13,3 s'],
           ['rf-300-12', '300', '12', '0,8636', '13,7 s'],
           ['rf-500-16', '500', '16', '0,8669', '15,0 s'],
           ['rf-600-24', '600', '24', '0,8636', '2,3 min']]),
('img', S + 'tp1_10_ui_runs.png', "Expérimentation tp1-decouverte dans l'interface : les 11 exécutions (1 + 5 de l'étape 4 + 5 du script de l'étape 8).", 16),
('img', S + 'tp1_11_ui_compare.png', 'Comparaison des cinq exécutions de l\'étape 4 (bouton Compare).', 16),
('p', "Le F1 de test passe de 0,663 à 0,855 entre 4 et 8 de profondeur, puis ne gagne plus que 0,012 jusqu'à 500 arbres et 16 de profondeur. "
      "Au-delà, il redescend à 0,864 alors que les métriques d'entraînement valent toutes 1 : la forêt de profondeur 24 apprend le jeu d'entraînement par cœur. "
      "La meilleure exécution est rf-500-16 (F1 0,8669)."),

('h1', '4. Registre, alias et rechargement (étapes 5 et 6)'),
('p', "Plutôt que de copier le Run ID à la main, src/enregistrer_tp1.py le lit avec mlflow.search_runs, trié par f1_test décroissant. "
      "Le modèle de rf-500-16 devient la version 1 de fraude-tp1 et reçoit l'alias production."),
('code', "best = mlflow.search_runs([exp.experiment_id], order_by=['metrics.f1_test DESC']).iloc[0]\n"
         "mv = mlflow.register_model(f'runs:/{best.run_id}/model', 'fraude-tp1')\n"
         "MlflowClient().set_registered_model_alias('fraude-tp1', 'production', mv.version)"),
('p', "Le premier rechargement a échoué. Le script de l'énoncé envoie montant = 8500, un entier, alors que la signature enregistrée par autolog déclare montant en double. "
      "MLflow refuse la conversion int64 vers float64 :"),
('img', S + 'tp1_06_erreur_signature.png', 'Erreur réelle : « Incompatible input types for column montant. Can not safely convert int64 to float64 ».', 16),
('p', "La correction tient en un caractère : 8500.0 au lieu de 8500. Après correction, le modèle chargé par son alias prédit 1 (transaction suspecte) pour 8 500 MAD payés la nuit par un client de 3 mois."),
('img', S + 'tp1_05_registre.png', 'Version 1 de fraude-tp1 (exécution rf-500-16) avec l\'alias production, puis rechargement par models:/fraude-tp1@production.', 16),
('img', S + 'tp1_12_ui_models.png', "Onglet Models : fraude-tp1, version 1, alias @production.", 15),

('h1', '5. Premier contact avec DVC (étape 7)'),
('code', "git init\ndvc init\ndvc add data/transactions.csv\nGet-Content data/transactions.csv.dvc\n(Get-Item data/transactions.csv.dvc).Length"),
('img', S + 'tp1_07_dvc.png', 'dvc add remplace le CSV par un pointeur de 102 octets.', 15),
('p', "Le pointeur pèse 102 octets pour un CSV de 85 902 octets. L'empreinte (cf9f6f86...) et la taille diffèrent de l'énoncé (6203c871..., 80 901 octets) : "
      "sous Windows, pandas termine chaque ligne par \\r\\n, soit 5 001 octets de plus pour 5 001 lignes. Le contenu des colonnes est le même, comme le confirment les F1 identiques."),

('h1', '6. Automatisation et premier commit (étape 8)'),
('p', "Le script run_tp1.ps1 rejoue la génération des données et les cinq entraînements. Je l'ai aussi copié sous le nom run_tp1.sh demandé dans les livrables ; son contenu reste du PowerShell."),
('img', S + 'tp1_08_auto.png', '.\\run_tp1.ps1 relance les cinq entraînements, qui retrouvent les mêmes F1.', 16),
('img', S + 'tp1_09_git.png', 'Premier commit du dépôt tp-mlops (13 fichiers, données exclues par .gitignore et suivies par DVC).', 15),

('h1', '7. Réponses aux questions'),
('p', "**1. Paramètre et métrique.** Un paramètre est un réglage fixé avant l'entraînement et enregistré une fois, par exemple max_depth = 16. "
      "Une métrique est un résultat mesuré après coup, qui peut être journalisé plusieurs fois (par époque, par exemple), par exemple f1_test = 0,8669."),
('p', "**2. F1 proches, durées différentes.** rf-300-12 (F1 0,8636, 13,7 s) et rf-600-24 (F1 0,8636, 2,3 min) en sont un cas réel. Je promeus rf-300-12 : à F1 égal, le modèle le plus petit "
      "coûte moins cher à entraîner, se charge plus vite et répond plus vite en inférence. Un écart de F1 de l'ordre du millième n'est d'ailleurs pas significatif sur 1 250 lignes de test."),
('p', "**3. Alias plutôt que numéro de version.** Le service charge models:/fraude-tp1@production. Pour changer de modèle, ou revenir en arrière, on déplace l'alias dans le registre ; "
      "le code et la configuration du service ne changent pas et n'ont pas à être redéployés."),
('p', "**4. Fichier .dvc.** Il contient l'empreinte md5 du fichier, sa taille, le type d'empreinte et le chemin. Le CSV lui-même va dans le cache DVC puis dans un stockage distant. "
      "Git ne doit pas le suivre : chaque version d'un gros fichier resterait pour toujours dans l'historique, que chaque clone télécharge, alors que Git est fait pour comparer du texte ligne à ligne."),
('p', "**5. Ce qu'il faudrait journaliser en plus.** Le commit Git du code et la version des données (l'empreinte md5 du .dvc), ainsi que les versions des bibliothèques (requirements ou conda.yaml) et la graine aléatoire."),

('h1', '8. Livrables'),
('liste', ["Dépôt C:\\mlops\\tp-mlops avec Git initialisé et un premier commit (figure 11).",
           "Comparaison des cinq exécutions dans MLflow (figure 5).",
           "Onglet Models avec la version enregistrée et son alias (figure 8).",
           "Scripts run_tp1.ps1 et run_tp1.sh fonctionnels (figure 10).",
           "Réponses aux cinq questions (section 7)."]),
]
construire(blocs, OUT)
