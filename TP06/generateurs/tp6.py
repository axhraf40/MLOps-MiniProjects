import sys; sys.path.insert(0, r'C:\mlops\tools')
from rapport import construire
S = r'C:\mlops\shots\\'
OUT = r'C:\Users\achra\Music\DEPLOIMENT D APP INTELLIGENTES\TP06-compte-rendu.docx'

blocs = [
('titre', ['TP 6 : Créer et déployer un modèle via une plateforme AutoML',
           "Déploiement d'applications intelligentes, partie 5",
           'Compte rendu',
           'Binôme : à compléter',
           'Date : 4 novembre 2026',
           'Poste : Windows 11 Famille, machine « H », session « achra »',
           'H2O-3 3.46.0.12, Java Temurin 17.0.21, FLAML 2.7.0, MLflow 3.18.0, Python 3.11.16']),

('h1', '1. Démarrer la plateforme H2O (étape 1)'),
('p', "Le poste a Java 21 par défaut. H2O-3 3.46 refuse de démarrer avec exactement le message annoncé par la fiche :"),
('img', S + 'tp6_01_java21.png', 'Avec Java 21 : « Only Java versions 8-17 are supported, system version is 21.0.12 ».', 15),
('p', "Plutôt que d'installer un JDK 17 pour tout le système (installateur winget avec droits administrateur, qui aurait changé la version de Java des autres logiciels), "
      "j'ai téléchargé l'archive Temurin 17 et l'ai décompressée dans C:\\mlops\\jdk. Le terminal d'H2O place ce JDK en tête de PATH pour sa seule session."),
('code', "$env:PATH = \"C:\\mlops\\jdk\\jdk-17.0.21+9\\bin;\" + $env:PATH\n$JAR = (python -c \"import h2o, os; print(os.path.dirname(h2o.__file__))\") + \"\\backend\\bin\\h2o.jar\"\njava -jar $JAR -port 54321"),
('img', S + 'tp6_02_h2o.png', 'H2O-3 démarré avec Java 17 : « Open H2O Flow in your web browser », édition communautaire.', 16),

('h1', '2. Recherche AutoML et enregistrement (étape 2)'),
('p', "src/h2o_automl.py reprend le découpage des TP 1 à 5, lance H2OAutoML avec max_models=10, seed=42 et sans Deep Learning, puis enregistre le meilleur modèle dans MLflow sous le nom fraude-h2o."),
('img', S + 'tp6_03_automl.png', 'Fin de la recherche : version 1 de fraude-h2o créée dans le registre MLflow.', 16),
('p', "Les lignes du classement et du F1 n'étaient pas visibles dans la fenêtre à la fin de l'exécution. Au lieu de relancer la recherche, ce qui aurait créé un projet AutoML_2, "
      "src/h2o_resultats.py relit le projet AutoML_1 dans le serveur H2O et recalcule le F1 du modèle retenu sur le jeu de test :"),
('img', S + 'tp6_04_leaderboard.png', 'Classement des 12 modèles du projet AutoML_1_20261104_184002 et F1 test du leader : 0,8613.', 16),
('p', "Mon classement diffère de celui de la fiche : aucun modèle XGBoost. Le journal de l'AutoML l'explique : « AutoML: XGBoost is not available; skipping it ». "
      "H2O ne fournit pas XGBoost sous Windows ; l'AutoML a complété le budget de 10 modèles avec des GBM, une grille de GBM, un GLM, un XRT et un DRF. "
      "Le leader reste StackedEnsemble_AllModels (AUC 0,98696) et son F1 test vaut 0,8613, contre 0,8464 dans la fiche."),

('h1', '3. Exploration dans H2O Flow (étape 3)'),
('img', S + 'tp6_05_flow_leaderboard.png', 'getLeaderboard dans H2O Flow : 12 modèles (10 de base + 2 ensembles) triés par AUC, et début de l\'EVENT LOG.', 16),
('img', S + 'tp6_06_flow_eventlog.png', "EVENT LOG : validation croisée à 5 plis, graine 42, XGBoost ignoré.", 16),
('p', "L'EVENT LOG confirme les réglages : « 5-fold cross-validation will be used » et « Build control seed: 42 ». Le meilleur modèle simple est ici GBM_1 (AUC 0,98561), que j'ai ouvert à la place de XGBoost_2."),
('img', S + 'tp6_07_flow_modele.png', 'Fiche du modèle GBM_1 dans H2O Flow.', 16),
('img', S + 'tp6_08_flow_importances_matrices.png', "GBM_1 : importance des variables, matrice d'apprentissage et matrice de validation croisée.", 16),
('p', "Ordre des variables : montant, freq_24h, anciennete, nuit. La matrice TRAINING reconnaît 410 fraudes sur 434 avec 50 fausses alertes sur 3 316 ; "
      "la matrice CROSS VALIDATION n'en reconnaît que 357, avec 78 fausses alertes. La première est plus optimiste parce que le modèle a déjà vu ces lignes ; "
      "la seconde mesure chaque ligne avec un modèle qui ne l'a pas apprise, ce qui donne une estimation proche du jeu de test."),

('h1', '4. Promotion et point de terminaison (étape 4)'),
('img', S + 'tp6_09_promo_flaml.png', 'Promotion de fraude-h2o v1, entraînement FLAML (lgbm, F1 0,8359) et promotion de fraude-flaml v1.', 16),
('img', S + 'tp6_10_serve_h2o.png', "mlflow models serve sur le port 8100 : le service se connecte au serveur H2O avant de démarrer Uvicorn.", 16),
('img', S + 'tp6_15_ui_registre.png', 'Registre MLflow : fraude-h2o et fraude-flaml avec l\'alias production.', 15),
('img', S + 'tp6_15b_ui_h2o.png', 'Page de fraude-h2o : version 1, alias @production.', 15),

('h1', '5. Client et latence, puis la même chaîne avec FLAML (étapes 5 et 6)'),
('img', S + 'tp6_11_client.png', 'src/client.py sur les ports 8100 (H2O) et 8101 (FLAML), deux séries chacun.', 16),
('p', "Les deux services décident 1 pour la transaction suspecte. H2O renvoie aussi les probabilités (p1 = 0,999993). Médiane H2O : 48,8 à 51,8 ms ; FLAML : 9,5 à 9,6 ms. "
      "L'écart est d'un facteur 5, pas 50 comme dans la fiche : sur ce poste, le service H2O répond plus vite que les 260 à 450 ms annoncés, mais il reste le plus lent. "
      "FLAML a retenu LightGBM avec un F1 de 0,8359, la valeur de la fiche, en une dizaine de secondes."),

('h1', '6. Panne contrôlée (étape 7)'),
('p', "J'ai arrêté le processus Java d'H2O puis relancé le serveur, sans toucher au service du port 8100."),
('img', S + 'tp6_12_panne.png', "Après redémarrage d'H2O : le port 8100 renvoie HTTP 400 (H2OKeyNotFoundArgumentException), le port 8101 répond normalement.", 16),
('p', "Erreur réelle : « Object 'StackedEnsemble_AllModels_1_AutoML_1_20261104_184002' not found in function: predict for argument: model ». Le modèle vivait dans la mémoire du serveur H2O et a disparu avec lui. "
      "Relancer mlflow models serve recharge le modèle dans le nouveau serveur et le service répond de nouveau :"),
('img', S + 'tp6_13_reprise.png', 'Après relance du service 8100 : prédiction 1 et probabilités.', 15),
('img', S + 'tp6_14_flaml_sans_h2o.png', "H2O arrêté : le service FLAML répond toujours ; tailles des trois modèles.", 16),

('h1', '7. Comparaison (étape 8)'),
('img', S + 'tp6_17_comparaison.png', 'Latence de la forêt du TP 3 (port 8000) et tableau reports/tp6_comparaison.md.', 15),
('table', [['Critère', 'Manuel (TP 3)', 'H2O AutoML', 'FLAML'],
           ['F1 sur le jeu test', '0,8669', '0,8613', '0,8359'],
           ['Modèle retenu', 'forêt 500 arbres, profondeur 16', 'Stacked Ensemble (11 modèles)', 'LightGBM'],
           ['Latence médiane (1 requête)', '40 ms', '48 à 52 ms', '9,5 ms'],
           ['Taille du modèle', '21,2 Mo (skops)', '5,2 Mo', '43 Ko'],
           ['Dépendances en production', 'Python', 'Python, Java 17, serveur H2O', 'Python'],
           ['Explicabilité', 'importances de variables', 'faible : méta-modèle sur 11 modèles', 'importances, 4 feuilles par arbre']]),
('p', "La fiche donne 7,8 Mo pour la forêt du TP 3 : c'est la taille de models/model.pkl (300 arbres, profondeur 12). La version servie en production au TP 3 est la forêt 500/16, qui pèse 21,2 Mo au format skops."),

('h1', '8. Réponses aux questions'),
('p', "**1. Stacked Ensemble.** Un méta-modèle (ici un GLM) combine les probabilités prédites par tous les modèles de base. Pour expliquer à un client pourquoi sa carte a été bloquée, "
      "il faut remonter dans onze modèles puis dans les poids du méta-modèle : aucune règle simple ne ressort, et il faut des outils comme SHAP pour donner une explication par décision."),
('p', "**2. max_models, seed, sans Deep Learning.** Un budget en nombre de modèles avec une graine donne la même suite de modèles à chaque exécution ; Deep Learning utilise plusieurs threads non déterministes par défaut. "
      "Avec max_runtime_secs=60, le nombre de modèles entraînés dépend de la vitesse du poste et de sa charge : deux exécutions donnent deux classements. Le TP 5 l'a montré avec FLAML, où le budget de 60 s a retenu XGBoost (F1 0,8359) et celui de 10 s LightGBM (F1 0,8514)."),
('p', "**3. Écart de latence.** Le service H2O convertit chaque requête en H2OFrame, l'envoie par HTTP au serveur Java, attend la prédiction des onze modèles de l'ensemble puis la reconvertit ; LightGBM prédit directement en mémoire dans le processus Python. "
      "Pour autoriser un paiement en temps réel, je prends FLAML : 9,5 ms, pas de serveur Java, 43 Ko."),
('p', "**4. « Object ... not found ».** Le service MLflow ne contient pas le modèle : il ne garde qu'une référence vers un objet stocké dans la mémoire d'un autre processus, le serveur H2O. Le service dépend de ce serveur et ne s'en rend pas compte. "
      "Pour le détecter, une sonde envoie régulièrement une transaction connue et vérifie le code 200 et la forme de la réponse ; c'est le flux 2 de Node-RED au TP 7, ou une tâche Prefect planifiée."),
('p', "**5. Quel modèle déployer.** La forêt du TP 3 a le meilleur F1 (0,8669) mais pèse 21 Mo. FLAML perd 0,03 de F1 et répond en 9,5 ms sans dépendance supplémentaire. "
      "Je déploierais la forêt si la qualité prime et la latence de 40 ms est acceptable ; pour l'autorisation en temps réel, FLAML, en surveillant son rappel. Critères au-delà du F1 : latence, taille, dépendances, reproductibilité, explicabilité."),
('p', "**6. Reconstruire le modèle H2O dans deux ans.** Le script h2o_automl.py, les données versionnées par DVC (empreinte du .dvc), la graine 42 et max_models=10, la version exacte d'H2O (3.46.0.12) et de Java (17), et l'OS : "
      "sous Windows, l'absence de XGBoost change la composition de l'ensemble. L'export MOJO n'étant pas disponible dans l'édition libre, il faut aussi garder le serveur capable de relire le format binaire."),

('h1', '9. Livrables'),
('liste', ["src/h2o_automl.py, src/h2o_resultats.py, src/flaml_automl.py, src/promouvoir.py et src/client.py dans C:\\mlops\\tp-mlops.",
           "Captures H2O Flow : classement et fiche d'un modèle avec importances (figures 5 à 8).",
           "Registre MLflow avec fraude-h2o et fraude-flaml en production (figures 11 et 12).",
           "Sorties du client sur les deux ports et erreur de l'étape 7 (figures 13 à 16).",
           "reports/tp6_comparaison.md (figure 17)."]),
]
construire(blocs, OUT)
