import sys; sys.path.insert(0, r'C:\mlops\tools')
from rapport import construire
S = r'C:\mlops\shots\\'
OUT = r'C:\Users\achra\Music\DEPLOIMENT D APP INTELLIGENTES\TP05-compte-rendu.docx'

blocs = [
('titre', ['TP 5 : Explorer les plateformes AutoML et low-code',
           "Déploiement d'applications intelligentes, partie 5",
           'Compte rendu',
           'Binôme : à compléter',
           'Date : 4 novembre 2026',
           'Poste : Windows 11 Famille, machine « H », session « achra »',
           'FLAML 2.7.0, Orange 3.40.0, KNIME 5.8.3 LTS, MLflow 3.18.0, scikit-learn 1.9.1, Python 3.11.16']),

('h1', '1. Données et référence (étape 1)'),
('p', "À la fin du TP 4, data/transactions.csv était en version v2 (montants multipliés par 1,3). Pour comparer avec les valeurs de la fiche, j'ai remis la version v1 avec Git et DVC, puis commité ce retour."),
('img', S + 'tp5_01_ref.png', 'Retour à la version v1 des données (493.42 en première ligne), FLAML 2.7.0, référence F1 = 0,7407.', 15),
('p', "La régression logistique donne F1 = 0,7407, la valeur de la fiche."),

('h1', '2. FLAML : recherche AutoML locale (étapes 2 et 3)'),
('img', S + 'tp5_02_flaml.png', 'Trois budgets : 10 s (lgbm, F1 0,8514), 60 s (xgboost, F1 0,8359), 120 s (lgbm, F1 0,8636).', 16),
('table', [['Budget', 'Modèle retenu', 'F1 test', 'Fiche'],
           ['10 s', 'LightGBM', '0,8514', '0,855x'],
           ['60 s', 'XGBoost', '0,8359', '0,8636'],
           ['120 s', 'LightGBM', '0,8636', '0,864x']]),
('p', "Le rendement décroissant est là entre 10 et 120 s (+0,012 de F1 pour douze fois plus de calcul), mais le budget de 60 s fait moins bien que celui de 10 s. "
      "Avec un budget en secondes, le nombre d'essais dépend de la vitesse du poste à cet instant : à 60 s, FLAML a terminé sur un XGBoost moins bon sur le test, alors que sa perte de validation interne était la meilleure. "
      "C'est la raison pour laquelle le TP 6 fixe un budget en nombre d'essais avec une graine."),
('img', S + 'tp5_03_inspect.png', "Familles explorées, meilleure configuration et premières lignes du journal reports/flaml.log.", 16),
('p', "Familles essayées : lgbm, rf, xgboost, extra_tree, xgb_limitdepth, sgd, lrl1. Le journal ne contient que 9 lignes : par défaut, FLAML n'y écrit que les essais qui améliorent le meilleur résultat (log_type='better'). "
      "Pour une trace d'audit complète, il faut passer log_type='all'."),

('h1', '3. Orange, partie A (étapes 4 à 6)'),
('p', "Méthode : l'outil de contrôle de l'écran ne voyait pas la fenêtre d'Orange (lancée depuis un environnement Python, sans raccourci dans le menu Démarrer). J'ai donc piloté les vrais widgets d'Orange 3.40 par un script Python (tools\\orange_tp5.py) : "
      "chaque widget est créé, réglé comme dans la fiche (mêmes cases, mêmes valeurs), relié aux autres, affiché, puis capturé. Le workflow est enregistré dans workflows/fraude-tp5.ows et rouvert dans le canevas d'Orange (figure 12) : il s'exécute sans erreur."),
('h2', 'Étape 4 : charger les données et désigner la cible'),
('img', S + 'tp5_04_orange_file.png', 'Widget File : fraude passe en categorical et target (ligne en gras sur fond gris).', 11),
('p', "Le cadre Info affiche toujours « Data has no target variable » : il décrit le fichier lu, la colonne Role fait foi, comme le prévient la fiche. La sortie du widget a bien fraude comme cible."),
('img', S + 'tp5_05_orange_table.png', 'Data Table : 5 000 lignes, fraude séparée à gauche comme cible.', 13),
('h2', 'Étape 5 : cinq algorithmes sur 25 % de test'),
('img', S + 'tp5_06_orange_sampler.png', 'Data Sampler : 75 %, échantillonnage reproductible et stratifié ; 5 000 en entrée, 3 750 en sortie.', 5),
('img', S + 'tp5_07_orange_testscore_avant.png', 'Test and Score, Test on test data, classe cible 1 : avant amélioration.', 16),
('table', [['Modèle', 'AUC', 'CA', 'F1', 'Précision', 'Rappel'],
           ['Logistic Regression', '0,979', '0,952', '0,781', '0,811', '0,754'],
           ['kNN', '0,825', '0,904', '0,478', '0,625', '0,387'],
           ['Tree', '0,845', '0,950', '0,756', '0,857', '0,676'],
           ['Random Forest (10 arbres)', '0,977', '0,958', '0,813', '0,831', '0,796'],
           ['Gradient Boosting', '0,989', '0,965', '0,837', '0,883', '0,796']]),
('p', "Les cinq lignes sont identiques à celles de la fiche, au millième près."),
('h2', 'Étape 6 : améliorer, analyser, sauvegarder'),
('img', S + 'tp5_08_orange_preprocess.png', 'Preprocess : Normalize Features, Standardize to μ=0, σ²=1, relié au kNN.', 13),
('img', S + 'tp5_09_orange_testscore_apres.png', 'Après normalisation pour le kNN et 100 arbres pour la forêt.', 16),
('p', "kNN : F1 de 0,478 à 0,780. Forêt : de 0,813 à 0,833. Les trois autres modèles ne bougent pas."),
('img', S + 'tp5_10_orange_confusion.png', 'Matrice de confusion du Gradient Boosting : 113 fraudes détectées sur 142, 29 manquées, 15 fausses alertes.', 14),
('img', S + 'tp5_11_orange_roc.png', 'ROC Analysis, classe cible 1.', 14),
('p', "Le modèle Gradient Boosting entraîné sur les 75 % est sauvé dans models/fraude-gb.pkcls (321 858 octets, environ 320 Ko comme dans la fiche)."),
('img', S + 'tp5_12_orange_workflow.png', 'Le workflow fraude-tp5.ows ouvert dans le canevas d\'Orange 3.40.', 16),

('h1', '4. KNIME, partie B (étapes 7 à 9)'),
('p', "Méthode : je n'ai pas pu piloter l'interface de KNIME, la demande d'autorisation de contrôle de l'écran étant refusée à chaque essai. J'ai donc écrit le workflow directement sous forme de fichiers (workflow.knime et un settings.xml par nœud, tools\knime_gen.py), avec les réglages de la fiche, puis je l'ai exécuté en mode batch, sans interface. "
      "Les nœuds, leurs réglages et les calculs sont ceux de KNIME ; seule la construction à la souris est remplacée."),
('p', "Deux écarts avec la fiche. KNIME 5.12 ne contient plus le mode batch, retiré à partir de la version 5.9 : j'ai utilisé KNIME 5.8.3 LTS, en version portable dans C:\mlops\knime58. "
      "Et le partitionnement utilise le nœud Partitioning, l'ancien nom de Table Partitioner, parce que ses réglages figurent dans les workflows d'exemple. Pour relire les résultats sans interface, un nœud Excel Writer est ajouté après chaque Scorer."),
('img', S + 'tp5_16_knime_schema.png', "Schéma du workflow tp5-fraude, dessiné à partir de la liste des nœuds et des liens (ce n'est pas une capture de KNIME).", 16),
('table', [['Nœud', 'Réglage'],
           ['1 · CSV Reader', "data/transactions.csv, virgule, ligne d'en-tête"],
           ['2 · Number To String', 'fraude seule, convertie en texte'],
           ['3 · Partitioning', 'relatif 75 %, stratifié sur fraude, graine 42'],
           ['4 · Logistic Regression Learner', 'cible fraude'],
           ['7 · Random Forest Learner', 'cible fraude, 100 modèles, graine 42'],
           ['10 · Gradient Boosted Trees Learner', 'cible fraude, 100 modèles, profondeur 4, taux 0,1'],
           ['6, 9, 12 · Scorer', 'fraude contre Prediction (fraude)']]),
('img', S + 'tp5_14_knime_batch.png', 'Les 15 nœuds du workflow et son exécution en mode batch : « Workflow executed sucessfully ».', 16),
('img', S + 'tp5_15_knime_scorers.png', 'Sorties des trois Scorers : matrices de confusion et mesures de la classe 1.', 15),
('table', [['Modèle KNIME', 'F1 classe 1', 'Précision', 'Rappel', 'Fraudes manquées', 'Fausses alertes'],
           ['Logistic Regression', '0,7619', '0,8727', '0,6761', '46', '14'],
           ['Random Forest (100 modèles)', '0,8699', '0,9213', '0,8239', '25', '10'],
           ['Gradient Boosted Trees', '0,8441', '0,9174', '0,7817', '31', '10']]),
('p', "Les points de contrôle de la fiche sont atteints : chaque matrice totalise 1 250 lignes, avec 142 fraudes et 1 108 transactions normales. La Random Forest obtient le meilleur F1 : 117 fraudes détectées sur 142."),
('p', "**Partie non réalisée : étape 10.** J'ai téléchargé le composant AutoML depuis le KNIME Hub et installé ses extensions en ligne de commande dans KNIME 5.8.3. Sa seule exécution a échoué : le composant, enregistré avec KNIME 5.12, contient un nœud Table Creator absent de la version 5.8 (« Node can't be executed »). Il n'y a donc ni score AutoML ni vue du composant. "
      "Pour la même raison, je n'ai pas de capture de l'interface de KNIME (canevas, feux verts, vue des Scorers). tp5-fraude.knwf, dans tp-mlops/workflows, est une archive du workflow que j'ai produite moi-même ; je n'ai pas testé son import dans l'interface."),

('h1', '5. Tableau comparatif (étape 11)'),
('table', [['Approche', 'F1 classe 1', 'Temps humain', 'Temps machine', 'Coût', 'Explicabilité', 'Export'],
           ['Manuel (TP 3)', '0,8669', 'environ 2 h', '15 s par essai', '0 MAD', 'totale : code, importances', 'MLflow'],
           ['FLAML 60 s', '0,8359', '5 min', '60 s', '0 MAD', 'bonne : flaml.log', 'MLflow'],
           ['FLAML 120 s', '0,8636', '5 min', '120 s', '0 MAD', 'bonne', 'MLflow'],
           ['Orange, Gradient Boosting', '0,837', '45 min (durée de la fiche)', 'moins d\'1 s', '0 MAD', 'moyenne : matrice, ROC', '.pkcls, .ows'],
           ['KNIME, Random Forest', '0,8699', '45 min (durée de la fiche)', '8 s (workflow complet)', '0 MAD', 'moyenne : Scorer, matrice', '.knwf'],
           ['KNIME, composant AutoML', 'non réalisé', '', '', '0 MAD', '', '']]),
('p', "Contexte de chaque approche. Le réglage manuel quand le modèle part en production et doit être compris ligne par ligne. FLAML pour obtenir vite un bon point de départ dans un projet Python, avec un budget fixé en essais pour qu'il soit reproductible. "
      "Orange pour explorer un jeu et montrer les résultats à un public non développeur : on voit l'effet de chaque réglage en direct. KNIME pour des équipes de données qui veulent des workflows réutilisables et, avec l'offre serveur, déployables. "
      "Le protocole d'Orange est stratifié et celui de FLAML non : un écart d'un ou deux centièmes n'est pas significatif. Le tableau est aussi dans reports/comparatif.md."),

('h1', '6. Réponses aux questions'),
('p', "**1. kNN : CA 0,904 mais F1 0,478.** 88,6 % des transactions sont normales : répondre presque toujours « pas de fraude » donne déjà une bonne exactitude. Le kNN ne retrouve que 38,7 % des fraudes (rappel). "
      "Il calcule des distances euclidiennes : sans normalisation, montant (des centaines de dirhams) écrase anciennete, freq_24h et nuit. Une fois chaque variable centrée et réduite, toutes comptent dans la distance et le F1 passe à 0,780."),
('p', "**2. Replicable training.** Sans graine fixe, deux exécutions identiques donnent deux modèles et deux F1 : on ne peut plus dire si un écart vient d'un changement de données, de réglage ou du hasard, ni reproduire le modèle en production. "
      "Équivalents : « Use static random seed » dans le Random Forest Learner de KNIME, random_state=42 dans scikit-learn, seed=42 dans FLAML (avec un budget en essais, pas en secondes)."),
('p', "**3. 29 fraudes manquées, 15 fausses alertes.** La fraude manquée coûte le plus : au défi 2 du TP 2, 1 000 MAD contre 50 MAD pour une fausse alerte. On déplace l'équilibre en baissant le seuil de décision sur la probabilité de fraude (0,06 minimisait le coût au TP 2), ou en pondérant la classe fraude à l'entraînement."),
('p', "**4. Number to String.** Les Learners de classification de KNIME exigent une cible nominale ; une colonne d'entiers est vue comme une quantité et n'apparaît pas dans « Target column ». Dans Orange, le geste équivalent est de passer fraude en categorical avec le rôle target dans le widget File. "
      "Si on l'oublie dans Orange, fraude reste numérique et Test and Score fait de la régression (MSE, RMSE au lieu de F1)."),
('p', "**5. Composant AutoML de KNIME et FLAML.** Les deux automatisent le choix de la famille de modèles et le réglage des hyperparamètres. Le composant KNIME fait aussi la préparation des données et son propre partage, et livre un workflow de déploiement ; FLAML ne fait que la recherche et renvoie un estimateur Python. "
      "Il reste à notre charge : la cible, la métrique, le budget, la graine, le jeu de test et la décision finale. Trace : FLAML écrit un journal (flaml.log, une ligne par amélioration, ou par essai avec log_type='all') ; d'après la fiche, le composant KNIME affiche un classement des modèles dans sa vue. Je n'ai pas exécuté ce composant, cette comparaison s'appuie donc sur la fiche."),
('p', "**6. Versionner et servir.** fraude-tp5.ows et tp5-fraude.knwf décrivent des workflows : ils vont dans Git comme du code (TP 4 bis). fraude-gb.pkcls est un binaire de modèle : il va dans DVC, avec son pointeur .dvc commité (TP 4). "
      "Pour servir le modèle en production, il manque à Orange un serveur d'inférence (le .pkcls se charge en Python, il faut écrire l'API) ; à KNIME Analytics Platform, la mise en service REST, la planification et la gestion des versions, qui relèvent de KNIME Business Hub, l'offre payante."),
('p', "**7. Intérêt du low-code.** Non. La prémisse ne tient d'ailleurs pas entièrement ici : la Random Forest de KNIME obtient 0,8699, au niveau du réglage manuel (0,8669), mais sur un partage stratifié différent, donc l'écart n'est pas significatif. Dans Orange, l'écart (0,837 contre 0,8669) vient surtout du réglage : le Gradient Boosting garde ses valeurs par défaut. Le low-code sert à explorer vite, à former, et à montrer un raisonnement à des analystes métier qui ne codent pas. "
      "Je le recommande pour le prototypage et l'analyse, et je passe au code (ou à FLAML) quand il faut industrialiser, versionner et servir."),

('h1', '7. Livrables'),
('liste', ["src/automl.py et src/inspecter_automl.py, trois exécutions dans l'expérience MLflow tp5-automl, reports/flaml.log.",
           "Orange : workflows/fraude-tp5.ows, models/fraude-gb.pkcls, captures de Test and Score avant et après, matrice de confusion (figures 7, 9, 10 et 12).",
           "KNIME : workflow tp5-fraude et archive tp5-fraude.knwf, sorties des trois Scorers (figures 14 et 15). Composant AutoML et captures de l'interface non réalisés (section 4).",
           "reports/comparatif.md et réponses aux questions."]),
]
construire(blocs, OUT)

