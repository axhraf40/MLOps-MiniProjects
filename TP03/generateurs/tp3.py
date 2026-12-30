import sys; sys.path.insert(0, r'C:\mlops\tools')
from rapport import construire
S = r'C:\mlops\shots\\'
OUT = r'C:\Users\achra\Music\DEPLOIMENT D APP INTELLIGENTES\TP03-compte-rendu.docx'

blocs = [
('titre', ['TP 3 : Enregistrer modèles et artefacts dans MLflow',
           "Déploiement d'applications intelligentes, partie 3",
           'Compte rendu',
           'Binôme : à compléter',
           'Date : 4 novembre 2026',
           'Poste : Windows 11 Famille, machine « H », session « achra »',
           'Python 3.11.16, MLflow 3.18.0, scikit-learn 1.9.1']),

('h1', '1. Remarques sur la fiche'),
('p', "La section Installation de la fiche reprend celle du TP 4 (dvc init, dvc remote add) ; DVC est déjà initialisé depuis le TP 1, et le stockage C:\\dvcstore est créé au TP 4. "
      "Deux autres écarts ont demandé une correction sous Windows : la boucle de l'étape 1 est écrite en bash, et la requête « invalide » de l'étape 7 est identique à la requête valide. Les deux sont traités plus bas."),

('h1', '2. Exécution complète journalisée (étape 1)'),
('p', "src/train_complet.py journalise les paramètres, quatre métriques (f1, precision, recall, roc_auc), trois tags (auteur, commit Git, jeu de données), deux artefacts (matrice de confusion, importances des variables) et le modèle avec un exemple d'entrée, d'où MLflow déduit la signature."),
('p', "J'ai fait deux changements par rapport à la fiche. Les colonnes sont converties en float64 avant l'entraînement : au TP 1, la signature mélangeait double (montant) et long (les autres), "
      "et une requête avec 8500 au lieu de 8500.0 était refusée. Et log_model reçoit skops_trusted_types=['sklearn.tree._tree.Tree'], comme au TP 2, sans quoi MLflow 3.18 refuse d'enregistrer une forêt au format skops."),
('img', S + 'tp3_01_train.png', 'La boucle bash de la fiche échoue sous PowerShell ; la version foreach donne F1 = 0,8549 ; 0,8636 ; 0,8669.', 16),
('p', "Les trois F1 sont ceux de l'énoncé. PowerShell refuse « for p in ... ; do ... done » (« Missing opening '(' after keyword 'for' ») ; la boucle foreach du TP 1 fait le même travail."),
('img', S + 'tp3_08_ui_run.png', "Exécution rf-500-16 : tags auteur, commit 1413f82 et jeu de données, modèle enregistré fraude v1, métriques.", 15),
('img', S + 'tp3_06_ui_artefacts.png', "Onglet Artifacts de rf-500-16 : confusion.png et importances.json.", 15),
('p', "Dans MLflow 3, le modèle n'apparaît plus dans l'onglet Artifacts de l'exécution : log_model crée un « Logged Model » (dossier mlartifacts/4/models/m-...), relié à l'exécution par son run_id. "
      "MLflow l'indique d'ailleurs au moment de l'enregistrement : « Run ... has no artifacts at artifact path 'model', registering model based on models:/m-... instead »."),

('h1', '3. Le modèle packagé (étape 2)'),
('img', S + 'tp3_02_model.png', 'Contenu du dossier du modèle et signature dans le fichier MLmodel.', 16),
('p', "Le dossier contient sept fichiers. model.skops (22 Mo) est la forêt sérialisée. MLmodel décrit les deux saveurs (python_function et sklearn), la version de scikit-learn (1.9.1), le format skops et la signature : "
      "quatre entrées de type double (montant, anciennete, freq_24h, nuit) et une sortie long. conda.yaml, python_env.yaml et requirements.txt décrivent l'environnement ; input_example.json et serving_input_example.json donnent un exemple de requête."),

('h1', '4. Registre, alias et retour arrière (étapes 3 à 5)'),
('img', S + 'tp3_03_registre.png', 'Trois versions enregistrées par F1 décroissant, alias staging et production, puis promotion et retour arrière.', 16),
('p', "Les versions 1, 2 et 3 correspondent aux F1 0,8669 ; 0,8636 et 0,8549. La version 1 porte production et la description « validee par le metier le 04/11/2026 », la version 2 porte staging. "
      "Le script de retour arrière charge toujours models:/fraude@production : il répond d'abord avec la version 2, puis avec la version 1, sans changement de code. Les deux prédisent 1 pour la transaction suspecte."),
('img', S + 'tp3_07_ui_models.png', "Onglet Models : trois versions de fraude, alias @production (v1, avec sa description) et @staging (v2).", 15),

('h1', '5. Service HTTP du modèle promu (étapes 6 et 7)'),
('img', S + 'tp3_04_serve.png', "mlflow models serve sert models:/fraude@production sur le port 8000.", 15),
('p', "Lancé depuis un terminal où le venv n'était pas activé, le service a d'abord échoué : mlflow lance la commande uvicorn, et Windows a trouvé celle de Python 3.13 installé sur le poste, sans MLflow. "
      "Le service démarre dès que le venv est activé dans le terminal."),
('img', S + 'tp3_05_client.png', 'Requête valide (prédiction 1), requête curl.exe (prédiction 0), puis requête sans la colonne nuit rejetée en HTTP 400.', 16),
('p', "La transaction suspecte (8 500 MAD, client de 3 mois, 9 transactions, la nuit) donne [1] ; une transaction ordinaire (120,50 MAD, client de 80 mois, de jour) donne [0]. "
      "Pour l'étape 7, j'ai retiré la colonne nuit. Le serveur répond HTTP 400 avec l'erreur SCHEMA_ENFORCEMENT_FAILED et le message « Model is missing inputs ['nuit'] » : la signature arrête la requête avant que le modèle ne soit appelé."),
('p', "Sous PowerShell, curl est un alias d'Invoke-WebRequest : il faut appeler curl.exe et échapper les guillemets du JSON."),

('h1', '6. Réponses aux questions'),
('p', "**1. Ce que contient le dossier model.** MLmodel : les saveurs, le format de sérialisation et la signature, qui permettent à n'importe quel outil MLflow de charger et de servir le modèle. "
      "requirements.txt et python_env.yaml (ou conda.yaml) : les bibliothèques et la version de Python à réinstaller. input_example.json : un exemple d'entrée qui documente le format attendu et sert à tester le service."),
('p', "**2. Version et alias.** Une version est un numéro fixe attribué à chaque modèle enregistré ; elle ne change jamais. Un alias est une étiquette qu'on déplace d'une version à l'autre. "
      "Le service charge l'alias pour qu'une promotion ou un retour arrière se fasse dans le registre, sans modifier ni redéployer le service."),
('p', "**3. Expliquer une décision vieille de six mois.** La version servie à cette date (alias et description dans le registre), l'exécution qui l'a produite (run_id), ses paramètres, ses métriques et sa matrice de confusion, "
      "le tag commit pour retrouver le code, le tag jeu_de_donnees pour retrouver les données, et les importances de variables pour expliquer ce qui pèse dans la décision."),
('p', "**4. Commit et version des données en tags.** Les paramètres et les métriques ne suffisent pas à rejouer un entraînement : il faut le code exact et les données exactes. Avec le commit 1413f82 et la version des données, "
      "git checkout puis dvc checkout recréent le contexte de l'exécution."),
('p', "**5. La signature pour l'équipe de l'API.** Elle donne le contrat d'entrée et de sortie (quatre colonnes double, une sortie entière) sans lire le code d'entraînement, et le serveur rejette déjà les requêtes mal formées avec un message clair, comme l'a montré l'étape 7."),

('h1', '7. Livrables'),
('liste', ["src/train_complet.py et les scripts registre_tp3.py, alias_tp3.py, retour_arriere_tp3.py dans C:\\mlops\\tp-mlops\\src.",
           "Onglet Artifacts d'une exécution (figure 3) et dossier du modèle (figure 4).",
           "Onglet Models avec les trois versions et les deux alias (figure 6).",
           "Trace de l'appel réussi et de l'appel invalide (figure 8)."]),
]
construire(blocs, OUT)
