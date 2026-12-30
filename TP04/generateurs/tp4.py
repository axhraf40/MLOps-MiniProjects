import sys; sys.path.insert(0, r'C:\mlops\tools')
from rapport import construire
S = r'C:\mlops\shots\\'
OUT = r'C:\Users\achra\Music\DEPLOIMENT D APP INTELLIGENTES\TP04-compte-rendu.docx'

blocs = [
('titre', ['TP 4 : Versionner données et expérimentations avec DVC',
           "Déploiement d'applications intelligentes, partie 4",
           'Compte rendu',
           'Binôme : à compléter',
           'Date : 4 novembre 2026',
           'Poste : Windows 11 Famille, machine « H », session « achra »',
           'DVC 3.67.1, Git 2.47.1, Python 3.11.16, scikit-learn 1.9.1']),

('h1', '1. Stockage distant (installation)'),
('p', "DVC est initialisé depuis le TP 1 dans C:\\mlops\\tp-mlops. Il reste à déclarer le stockage distant, ici le dossier C:\\dvcstore. Avec S3 ou MinIO, seule cette ligne changerait."),
('img', S + 'tp4_01_remote.png', 'dvc remote add -d local C:\\dvcstore, puis commit de .dvc/config.', 15),

('h1', '2. Mesurer le problème (étape 1)'),
('img', S + 'tp4_02_gros.png', 'Un CSV de 32,8 Mo commité dans Git : le dossier .git passe de 0,1 à 13,2 Mo et y reste après git reset --hard.', 15),
('p', "Git compresse le fichier (13,1 Mo ajoutés pour 32,8 Mo de CSV), mais après git reset --hard HEAD~1, le dossier .git pèse toujours 13,2 Mo : l'objet reste dans le dépôt tant qu'il n'est pas nettoyé, et il aurait été transmis à tous les clones s'il avait été poussé. "
      "La commande rm -f de la fiche échoue sous PowerShell : -f est ambigu entre -Filter et -Force. Ici git reset --hard supprime de toute façon le fichier, puisqu'il était suivi."),

('h1', '3. Deux versions des données (étapes 2 et 3)'),
('img', S + 'tp4_03_v1v2.png', 'Pointeur v1, tag v1, dvc push ; puis montants multipliés par 1,3, dvc status, tag v2, dvc push.', 15),
('p', "Le jeu était déjà suivi par DVC depuis le TP 1 : le commit « data: jeu de donnees v1 » n'avait rien à enregistrer et le tag v1 est posé sur le commit précédent, qui contient déjà ce pointeur. "
      "Après la nouvelle collecte, dvc status signale « modified: data\\transactions.csv » ; dvc add met à jour le pointeur, Git le commite sous le tag v2, et dvc push envoie le nouveau contenu."),

('h1', '4. Retour arrière complet (étape 4)'),
('img', S + 'tp4_04_checkout.png', 'git checkout v1 puis dvc checkout : 493.42 ; retour sur main : 641.45.', 15),
('p', "La première ligne passe de 493,42 à 641,45 MAD, soit 493,42 × 1,3 = 641,446 arrondi. Mes valeurs diffèrent de celles de la fiche (339,34 et 441,14) mais le rapport de 1,3 est le même. "
      "Git restaure le pointeur, DVC remet le contenu correspondant : les deux commandes vont par paire."),

('h1', '5. Le pipeline dans dvc.yaml (étape 5)'),
('code', "stages:\n  preparer:\n    cmd: python src/preparer.py\n    deps: [src/preparer.py, data/transactions.csv]\n    params: [preparation.test_size]\n    outs: [data/prepare]\n"
         "  entrainer:\n    cmd: python src/entrainer.py\n    deps: [src/entrainer.py, data/prepare]\n    params: [entrainement.n_estimators, entrainement.max_depth]\n    outs: [models/model.pkl]\n"
         "  evaluer:\n    cmd: python src/evaluer.py\n    deps: [src/evaluer.py, models/model.pkl, data/prepare]\n    metrics:\n    - reports/metrics.json:\n        cache: false"),
('img', S + 'tp4_05_repro.png', 'Premier dvc repro : les trois étapes tournent, dvc.lock est créé ; dvc dag dessine le graphe.', 15),
('p', "Sur les données v2, le F1 reste 0,8636 : multiplier montant par 1,3 ne change pas l'ordre des valeurs, et une forêt aléatoire ne dépend que de cet ordre. dvc dag affiche data/transactions.csv.dvc, puis preparer, entrainer et evaluer."),

('h1', '6. Cache et déclenchement ciblé (étape 6)'),
('img', S + 'tp4_06_cache.png', 'Second dvc repro sans changement : tout est sauté. Avec max_depth = 6 : seules entrainer et evaluer tournent.', 15),
('p', "Sans changement, DVC compare les empreintes des dépendances à celles de dvc.lock et ne relance rien. Après le passage de max_depth à 6, l'étape preparer est sautée (ses dépendances n'ont pas bougé) ; "
      "entrainer dépend de entrainement.max_depth et repart, evaluer dépend de model.pkl et repart aussi. F1 = 0,8306, la valeur de la fiche."),

('h1', '7. Expérimentations (étape 7)'),
('img', S + 'tp4_07_exp.png', 'Trois dvc exp run, le tableau dvc exp show et dvc metrics diff HEAD.', 16),
('table', [['Expérimentation', 'n_estimators', 'max_depth', 'F1', 'Précision', 'Rappel'],
           ['main (commit)', '300', '6', '0,8306', '0,9035', '0,7687'],
           ['eerie-snot', '300', '8', '0,8594', '0,9016', '0,8209'],
           ['wiser-ords', '300', '16', '0,8626', '0,8828', '0,8433'],
           ['cissy-gust', '600', '20', '0,8593', '0,8760', '0,8433']]),
('p', "Aucun commit Git n'est créé : DVC range chaque expérimentation dans des références Git cachées. La dernière (cissy-gust) est appliquée à l'espace de travail, ce que montre dvc metrics diff HEAD (+0,0287 de F1 par rapport au commit). "
      "Avant l'étape 8, j'ai remis n_estimators 300 et max_depth 12, les réglages de référence attendus par le TP 7, et relancé dvc repro."),

('h1', '8. Travail en équipe (étape 8)'),
('img', S + 'tp4_08_clone.png', 'Commit et tag v3, clone dans %TEMP%\\collegue : le CSV est absent, dvc pull le récupère.', 15),
('img', S + 'tp4_09_md5.png', 'Même empreinte MD5 dans le clone, dans le projet et dans le pointeur .dvc.', 15),
('p', "Le clone ne contient que transactions.csv.dvc. dvc pull rapatrie 5 fichiers et en restaure 4 (le CSV, data/prepare, models/model.pkl). L'empreinte 21E20379... est la même des deux côtés et dans le pointeur."),

('h1', '9. Réponses aux questions'),
('p', "**1. Taille de .git.** git reset déplace la branche mais ne supprime pas les objets : le blob du gros fichier reste dans .git/objects, encore référencé par le reflog. Il faudrait expirer le reflog et lancer git gc, et ce serait impossible sur des clones déjà faits."),
('p', "**2. Le fichier .dvc.** Il contient l'empreinte md5, la taille, le type d'empreinte et le chemin du fichier. Les données sont dans le cache local .dvc/cache, rangées par empreinte, et dans le stockage distant C:\\dvcstore après dvc push."),
('p', "**3. git checkout v1 sans dvc checkout.** Le pointeur dit v1 mais le CSV reste en v2. Le collègue entraîne sur les montants de v2 en croyant reproduire v1, sans message d'erreur, seul dvc status le signalerait. Ses résultats ne correspondraient à aucune version commitée."),
('p', "**4. preparer non rejouée.** Ses dépendances (src/preparer.py, data/transactions.csv, preparation.test_size) ont les mêmes empreintes que dans dvc.lock ; max_depth n'en fait pas partie. DVC ne relance que les étapes dont une dépendance a changé, et celles qui en dépendent."),
('p', "**5. DVC et MLflow.** DVC versionne les données, le pipeline et ses sorties avec Git, et sait rejouer seulement ce qui a changé. MLflow journalise chaque exécution (paramètres, métriques, artefacts), compare dans une interface, et gère le registre et le service des modèles. "
      "Ils se recouvrent sur les métriques et les expérimentations, mais un projet a besoin des deux : DVC pour retrouver les données exactes, MLflow pour suivre et livrer les modèles."),

('h1', '10. Livrables'),
('liste', ["dvc.yaml, params.yaml, dvc.lock et data/transactions.csv.dvc commités dans C:\\mlops\\tp-mlops (tags v1, v2, v3).",
           "Sortie des deux dvc repro consécutifs (figures 5 et 6).",
           "Tableau dvc exp show des trois expérimentations (figure 7).",
           "Clone + dvc pull avec empreintes MD5 identiques (figures 8 et 9)."]),
]
construire(blocs, OUT)
