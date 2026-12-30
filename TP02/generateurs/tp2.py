import sys; sys.path.insert(0, r'C:\mlops\tools')
from rapport import construire
S = r'C:\mlops\shots\\'
OUT = r'C:\Users\achra\Music\DEPLOIMENT D APP INTELLIGENTES\TP02-compte-rendu.docx'

blocs = [
('titre', ['TP 2 : Mettre en œuvre un pipeline MLOps simple',
           "Déploiement d'applications intelligentes, partie 2",
           'Compte rendu',
           'Binôme : à compléter',
           'Date : 4 novembre 2026',
           'Poste : Windows 11 Famille, machine « H », session « achra »',
           'Python 3.11.16, MLflow 3.18.0, scikit-learn 1.9.1, PyYAML 6.0.3, matplotlib 3.11.2']),

('h1', '1. Schéma du pipeline'),
('p', "Le pipeline lit tous ses réglages dans params.yaml. Chaque étape est un script indépendant qui lit les fichiers de l'étape précédente et écrit les siens :"),
('code', "params.yaml\n"
         "    |\n"
         "data/transactions.csv --> [valider] --> [preparer] --> data/prepare/train.csv, test.csv\n"
         "                                              |\n"
         "                                         [entrainer] --> models/model.pkl\n"
         "                                              |\n"
         "                                          [evaluer] --> reports/metrics.json, confusion.png\n"
         "                                              |\n"
         "                        regle : f1 >= seuil_f1 ?  oui --> registre MLflow (fraude-tp2)\n"
         "                                                  non --> tag statut=refuse, code de sortie 1"),
('p', "pipeline.py ouvre une exécution MLflow parente et une exécution enfant par étape. L'étape valider a été ajoutée en tête pour le défi 3."),

('h1', '2. Les trois étapes lancées une à une (étapes 1 à 4)'),
('img', S + 'tp2_01_etapes.png', 'params.yaml, puis preparer, entrainer et evaluer lancés à la main.', 15),
('p', "On obtient 3 750 lignes d'entraînement et 1 250 de test, puis F1 = 0,8636, précision 0,8769 et rappel 0,8507 : les valeurs de l'énoncé, puisque le découpage est le même qu'aux TP 1 et 3 (random_state 42, sans stratification)."),

('h1', '3. Orchestration avec règle de validation (étape 5)'),
('p', "La première exécution de pipeline.py a échoué dès l'étape preparer avec « ModuleNotFoundError: No module named 'yaml' », alors que PyYAML est bien installé dans le venv."),
('img', S + 'tp2_02_erreur_python.png', "Difficulté réelle : le sous-processus « python » n'est pas celui du venv.", 16),
('p', "Cause : sous Windows, le python.exe d'un venv créé à partir de l'interpréteur installé par uv relance l'interpréteur de base. Quand pipeline.py appelle subprocess.run(['python', ...]), "
      "Windows cherche d'abord python.exe dans le dossier de l'exécutable en cours, celui de l'interpréteur de base, qui n'a pas PyYAML. "
      "Correction : appeler le même interpréteur que le pipeline avec sys.executable."),
('code', "subprocess.run([sys.executable, f'src/{etape}.py'], check=True) # meme interpreteur que le pipeline"),
('img', S + 'tp2_02_pipeline.png', 'Pipeline accepté : F1 0,8636 >= 0,82, version 1 de fraude-tp2, code de sortie 0.', 16),

('h1', '4. Le garde-fou en action (étape 6)'),
('img', S + 'tp2_03_refus.png', 'Avec max_depth = 2 : F1 0,2013 < 0,82, modèle refusé, code de sortie 1.', 16),
('p', "Le modèle à profondeur 2 ne repère que 11 % des fraudes (rappel 0,1119) avec une précision de 1 : il ne signale que les cas évidents. Le pipeline s'arrête par SystemExit, ce qui donne le code de sortie 1, et n'enregistre aucune version."),
('img', S + 'tp2_09_ui_refus.png', "Exécution parente refusée : statut Failed, tag statut = refuse, trois exécutions enfants, aucun modèle enregistré.", 15),
('img', S + 'tp2_08_ui_runs.png', "Expérimentation tp2-pipeline : une exécution parente dépliée avec ses trois enfants ; la troisième ligne est le refus.", 15),
('img', S + 'tp2_10_ui_artefact.png', 'Matrice de confusion journalisée comme artefact de l\'exécution parente : 114 fraudes détectées, 20 manquées, 16 fausses alertes.', 15),

('h1', '5. Pipeline portable avec mlflow run (étape 7)'),
('img', S + 'tp2_04_mlrun.png', "mlflow run . --env-manager local --experiment-name tp2-pipeline : version 2 créée, « succeeded ».", 16),
('p', "mlflow run crée lui-même l'exécution parente ; il lit l'adresse du serveur dans la variable MLFLOW_TRACKING_URI, puisque la commande ne lit pas le code Python avant de démarrer."),

('h1', '6. Défis'),
('h2', 'Défi 1 : le meilleur modèle sous contraintes'),
('p', "La forêt de référence pèse 8,15 Mo et prédit les 1 250 lignes en 34,3 ms sur ce poste ; la latence maximale vaut donc 11 ms. Il n'y a pas de serveur commun de salle : pipeline_defi.py journalise sur le serveur local, dans l'expérience defi-tp2."),
('p', "Indice de l'énoncé : la règle qui a généré les données est linéaire en log10(montant), anciennete, freq_24h et nuit. J'ai donc ajouté à src/entrainer_defi.py un modèle algo: logreg : "
      "une transformation log10 de montant, une standardisation, puis une régression logistique, le tout dans un Pipeline scikit-learn sauvegardé dans models/model.pkl."),
('img', S + 'tp2_05_defi1.png', 'Trois essais du défi 1 : forêt de référence, forêt 60 arbres / profondeur 14, régression logistique sur log10(montant).', 16),
('table', [['Essai', 'F1', 'Taille', 'Latence', 'Contraintes'],
           ['Forêt 300 arbres, profondeur 12', '0,8636', '8,15 Mo', '35,2 ms', 'non'],
           ['Forêt 60 arbres, profondeur 14', '0,8615', '1,65 Mo', '7,7 ms', 'oui'],
           ['Régression logistique, log10(montant)', '0,8593', '< 0,01 Mo', '2,3 ms', 'oui']]),
('p', "Analyse : la petite forêt garde le meilleur F1 sous contraintes (0,8615). La régression logistique perd 0,002 de F1 mais est quinze fois plus rapide que la limite et tient en quelques kilo-octets ; "
      "comme elle suit la forme de la règle de génération, je m'attends à ce qu'elle se dégrade moins sur le jeu caché que la forêt, qui peut sur-apprendre. C'est elle que je soumettrais."),
('h2', 'Défi 2 : le seuil qui coûte le moins cher'),
('img', S + 'tp2_06_defi2.png', 'Recherche du seuil de décision qui minimise le coût (fraude manquée 1 000 MAD, fausse alerte 50 MAD).', 15),
('p', "Au seuil 0,50, le coût est de 20 800 MAD (20 fraudes manquées, 16 fausses alertes). Le meilleur seuil est 0,06 : 7 600 MAD (2 fraudes manquées, 112 fausses alertes), soit 13 200 MAD d'économie sur 1 250 transactions. "
      "Le prix : l'équipe qui traite les alertes passe de 16 à 112 dossiers à vérifier, sept fois plus de travail, avec 1 alerte justifiée sur 2 environ au lieu de 7 sur 8."),
('h2', 'Défi 3 : refuser les mauvaises données'),
('img', S + 'tp2_07_defi3.png', 'src/valider.py accepte le vrai fichier, refuse le fichier corrompu (code 1), puis le pipeline commence par la validation.', 16),
('p', "Les contrôles ajoutés : colonnes attendues, valeurs manquantes, montant > 0, nuit dans {0, 1}, freq_24h >= 1, taux de fraude entre 1 % et 50 %. Le fichier corrompu déclenche trois erreurs (25 valeurs manquantes, 40 montants négatifs, nuit = 3) et le code de sortie 1. "
      "Placée en tête de pipeline.py, l'étape valider arrête la chaîne avant tout entraînement : check=True transforme le code 1 en exception."),
('h2', 'Défi 4 : reproductibilité croisée'),
('p', "Sans second binôme, j'ai joué les deux rôles sur le même poste : le dépôt tp-mlops sert de dépôt d'origine, et un clone dans %TEMP%\\collegue récupère les données par dvc pull depuis C:\\dvcstore (TP 4). Le collègue installe requirements.txt puis lance mlflow run."),
('img', S + 'tp2_11_defi4.png', 'Clone : pip install -r requirements.txt, mlflow run, puis comparaison des deux metrics.json.', 16),
('p', "Les métriques sont identiques au chiffre près (F1 0,8636, précision 0,8769, rappel 0,8507). Ce qui a empêché la reproduction du premier coup, avant ce test : le requirements.txt n'existait pas ; le CSV n'était pas dans Git ; le pipeline appelait le mauvais Python (section 3). "
      "Limite du test : même machine, même version de Python et de numpy. Sur un autre poste, il faudrait aussi fixer la version de Python, et vérifier que les fins de ligne du CSV (\\r\\n sous Windows) ne changent pas son empreinte DVC."),

('h1', '7. Réponses aux questions'),
('p', "**1. Ne jamais refaire le découpage dans l'entraînement.** Si entrainer.py découpait lui-même, rien ne garantirait que evaluer.py teste sur des lignes que le modèle n'a pas vues : un changement de graine ou de proportion dans un seul script mélangerait entraînement et test. Écrire train.csv et test.csv une fois fige l'évaluation."),
('p', "**2. Parent et enfants.** L'exécution parente regroupe une passe complète du pipeline avec ses paramètres et ses métriques finales ; chaque enfant donne la durée et l'état de son étape. On voit tout de suite quelle étape a échoué et laquelle coûte le plus, et l'interface replie les enfants sous le parent au lieu d'aligner des exécutions sans lien."),
('p', "**3. Choisir le seuil de 0,82.** À partir du métier : le coût d'une fraude manquée et d'une fausse alerte (défi 2), et la performance du modèle actuellement en production. Un seuil raisonnable est « au moins aussi bon que le modèle en place », mesuré sur un jeu de test fixe, plutôt qu'un chiffre arbitraire."),
('p', "**4. params.yaml non versionné.** Deux personnes obtiennent deux modèles différents sans pouvoir dire pourquoi. MLflow garde les paramètres de chaque exécution, mais pas le fichier qui les a produits : impossible de rejouer un résultat à partir du dépôt. C'est ce que règle le TP 4 (params.yaml commité, dvc.lock)."),
('p', "**5. Étape la plus coûteuse.** L'entraînement. Sur un vrai jeu, il faut éviter de le relancer quand rien n'a changé (cache, ce que fait DVC au TP 4), et le faire tourner sur une machine adaptée, séparément de la préparation."),
('p', "**6. stratify et F1 0,7849.** Le modèle n'est pas forcément moins bon : le jeu de test n'est plus le même. On mesure un F1 sur 1 250 lignes précises, et changer ces lignes change le chiffre de plusieurs centièmes. Comparer deux modèles n'a de sens que sur le même jeu de test ; pour juger la stabilité il faudrait plusieurs découpages (validation croisée)."),

('h1', '8. Livrables'),
('liste', ["src/preparer.py, src/entrainer.py, src/evaluer.py, pipeline.py, params.yaml et MLproject dans C:\\mlops\\tp-mlops.",
           "Captures de l'exécution parente avec ses enfants et de l'exécution refusée (figures 4 à 6).",
           "Schéma du pipeline (section 1) et réponses aux six questions (section 7).",
           "Code, sortie et analyse des quatre défis (section 6)."]),
]
construire(blocs, OUT)


