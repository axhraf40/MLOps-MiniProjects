import sys; sys.path.insert(0, r'C:\mlops\tools')
from rapport import construire
S = r'C:\mlops\shots\tp11\\'
OUT = r'C:\Users\achra\Music\DEPLOIMENT D APP INTELLIGENTES\TP11-compte-rendu.docx'

blocs = [
('titre', ['TP 11 : Applications web et mobile pour le modèle',
           "Déploiement d'applications intelligentes, partie 9",
           'Compte rendu',
           'Binôme : à compléter',
           'Date : 3 décembre 2026',
           'Poste : Windows 11 Famille, machine « H », session « achra »',
           'Python 3.11 (.venv), FastAPI 0.162, Flask 3.1.3, Django 6.1.3 (Python 3.13), Node.js 22.16, Expo SDK 58, React Native 0.88, Docker 29.4']),

('h1', '1. Mise en place et écarts avec la fiche'),
('p', "Le projet est dans C:\\mlops\\tp-mlops\\tp11-projet. L'API vient du dossier tp10-api du TP 10 (modèle RandomForest, scikit-learn 1.9.1). "
      "Le fil rouge est le dossier de Mme Benali : 1 800 MAD, 30 mois d'ancienneté, 4 opérations en 24 h, de nuit. Il doit donner 0,8899 partout."),
('p', "Sur ce poste, les ports 8000, 8001, 8080 et 9000-9001 sont occupés par d'autres services (Airbyte, Airflow, MinIO) et les TP 9 et 10 tournent en parallèle. J'ai donc décalé tous les ports du TP dans la plage 8200-8299 :"),
('table', [['Service', 'Port de la fiche', 'Port utilisé ici'],
           ['API (uvicorn puis conteneur)', '8000', '8200'],
           ['Site Flask', '5000', '5000'],
           ['Site Django', '8080', '8280'],
           ['Expo web (React Native)', '8081', '8281'],
           ['Flutter web (non utilisé)', '8082', '8282'],
           ['Serveur muet', '8998', '8298'],
           ['Port sans serveur (API arrêtée)', '8999', '8299']]),
('p', "Les autres écarts : Django 6.1.3 tourne dans un environnement séparé en Python 3.13 (.venv313), parce que Django 6 exige Python 3.12 ou plus et que l'environnement du cours est en Python 3.11. "
      "Parcours mobile : React Native, parce que le SDK Flutter n'est pas installé (« flutter » n'est pas reconnu, figure 15). "
      "Le compte d'administration Django a été créé avec createsuperuser --noinput, le mot de passe étant lu dans un fichier local web_django/admin.env non commité. "
      "Uvicorn est lancé avec --no-use-colors : sans cette option, la fenêtre conhost affiche les codes de couleur ANSI en clair."),
('img', S + 'tp11_01_projet.png', "Étape 1 : vérification de l'environnement et copie de l'API du TP 10 dans tp11-projet/api.", 15),
('p', "Le Dockerfile copié lance maintenant api.main:app au lieu de api.main_securisee:app. Il garde l'utilisateur non root « app » du TP 10."),

('h1', '2. Partie A : API avec CORS lu dans .env (étape 2)'),
('p', "api/main.py est le fichier complet de la fiche (88 lignes). La liste des pages autorisées est lue dans ORIGINES_WEB et affichée au démarrage. Le fichier .env contient la clé et les deux origines, adaptées aux ports 8281 et 8282."),
('img', S + 'tp11_02_env.png', 'Fichier .env, bloc CORS de main.py et script verifier_cors.py (ports 8200, 8281, 8282).', 15),
('img', S + 'tp11_03_api_demarrage.png', "Terminal 1 : l'API démarre sur 0.0.0.0:8200 et liste les deux origines autorisées.", 15),
('img', S + 'tp11_04_verif.png', 'Terminal 2 : /health, prédiction de Mme Benali (0.8899) et vérification CORS.', 15),
('p', "Résultat : 200 sur /health, probabilité 0.8899 pour Mme Benali, 8281 et 8282 autorisées (200), 9999 refusée (400)."),
('p', "**Diagnostic CORS rejoué.** API relancée sans --env-file (la clé étant mise dans $env:API_KEY, sinon main.py s'arrête sur KeyError). La ligne de démarrage affiche « AUCUNE » et les trois origines sont refusées avec un 400."),
('img', S + 'tp11_05a_api_aucune.png', 'API lancée sans --env-file : origines autorisées AUCUNE, trois OPTIONS en 400.', 15),
('img', S + 'tp11_05b_cors_aucune.png', 'verifier_cors.py dans ce cas : trois pages REFUSEE.', 13),

('h1', "3. Contrat et adresse de l'API (étape 3)"),
('img', S + 'tp11_07_docs.png', 'Page /docs : POST /v1/predict déplié, corps attendu, réponses 200 et 422.', 11),
('table', [['Champ envoyé', 'Type', 'Bornes', 'Champ renvoyé', 'Type'],
           ['montant', 'float', '> 0 et <= 1 000 000', 'fraude', 'bool'],
           ['anciennete', 'int', '0 à 600 mois', 'probabilite', 'float'],
           ['freq_24h', 'int', '0 à 500', 'version_modele', 'str'],
           ['nuit', 'int', '0 ou 1', 'id_requete', 'str (8 caractères)']]),
('p', "Codes : 200 prédiction ; 401 clé absente ou invalide ; 422 données hors bornes, mal typées ou champ en trop ; 429 au-delà de 60 requêtes par minute pour une clé. "
      "La page /docs ne documente que 200 et 422 : 401 et 429 sont levés dans les dépendances verifier_cle et limiter_debit et n'apparaissent pas dans le schéma OpenAPI."),
('img', S + 'tp11_06_adresse.png', "Adresses IPv4 du poste et appel de /health par l'adresse Wi-Fi 10.22.8.233.", 13),
('p', "L'adresse Wi-Fi du poste est 10.22.8.233 (les autres cartes sont VMware et WSL). L'API y répond 200 parce qu'elle écoute sur 0.0.0.0. Un téléphone sur le même Wi-Fi utiliserait http://10.22.8.233:8200."),

('h1', '4. Partie B : site Flask (étapes 4 et 5)'),
('p', "Flask 3.1.3 était déjà dans l'environnement : pip install flask répond « Requirement already satisfied ». Le site charge api/models/model.pkl et prédit lui-même."),
('img', S + 'tp11_08_flask_install.png', 'pip install flask et fichiers de web_flask.', 14),
('img', S + 'tp11_09_flask_v1_terminal.png', 'Terminal 3 : flask --app web_flask/app run --port 5000 (version 1).', 15),
('img', S + 'm_flask.png', 'Site Flask : Mme Benali, -5 et « abc » avec la version 1, puis -5 avec la version 2.', 16.5),
('table', [['Saisie', 'Version 1', 'Version 2'],
           ['Mme Benali', 'Fraude probable : probabilite 0.8899', 'Fraude probable : probabilite 0.8899'],
           ['montant -5', 'Transaction normale : probabilite 0.0011', 'Valeur hors bornes : montant'],
           ['montant abc', 'Tous les champs doivent etre des nombres.', 'Tous les champs doivent etre des nombres.']]),
('p', "Avec la version 1, un montant de -5 produit un verdict (0,0011) : la seule vérification est « est-ce un nombre ». La version 2 ajoute les bornes de l'API et refuse -5 sans appeler le modèle."),
('img', S + 'tp11_10_flask_v2_terminal.png', 'Terminal 3 : version 2 relancée, deux POST traités.', 15),

('h1', '5. Partie B : site Django 6.1.3 (étapes 6 à 9)'),
('p', "Django 6 exige Python 3.12 ou plus, et l'environnement du cours est en Python 3.11. Une première passe a été faite avec Django 5.2.20 dans cet environnement ; elle est remplacée ici par Django 6.1.3, la version de la fiche. "
      "Python 3.13.3 était déjà installé sur le poste (py -0) : j'ai créé un environnement séparé tp11-projet\\.venv313 plutôt que de télécharger Python 3.12 sur la connexion lente. Il ne contient que Django 6.1.3, python-dotenv et requests, car le site Django ne charge pas le modèle. L'API reste dans l'environnement du cours."),
('img', S + 'tp11_dj6_00_env.png', 'Environnement .venv313 : Python 3.13.3, Django 6.1.3, python-dotenv et requests.', 14),
('img', S + 'tp11_dj6_01_creer.png', 'pip install django==6.1.3, startproject banque, startapp fraude.', 15),
('p', "Les roues ont été téléchargées d'abord en arrière-plan (pip download, 8,4 Mo pour Django), puis installées avec --find-links. Les fichiers models.py, forms.py, views.py, urls.py, admin.py, le gabarit et la fin de settings.py sont ceux de la fiche. Seule différence : API_URL vaut par défaut http://localhost:8200/v1/predict."),
('img', S + 'tp11_dj6_02a_fichiers.png', 'Fin de banque/settings.py, fichiers de l\'application fraude, check et migration 0001_initial appliquée.', 15),
('img', S + 'tp11_dj6_02_base.png', 'makemigrations fraude, migrate (19 migrations) et création du compte prof.', 15),
('img', S + 'tp11_dj6_03_runserver.png', 'Terminal 3 : runserver 8280, « Django version 6.1.3 ».', 15),
('img', S + 'm_django_dj6.png', 'Site Django 6 : Mme Benali, -5 bloqué par le navigateur, -5 refusé par Django, API arrêtée.', 16.5),
('p', "Sur l'image 2, la bulle « Value must be greater than or equal to 0.01. » est celle d'Edge ; le bandeau rouge sous le bouton a été ajouté par le script de capture pour écrire ce message en texte. "
      "Pour l'image 3, le script exécute document.forms[0].noValidate = true comme le demande la fiche, et Django répond « Assurez-vous que cette valeur est supérieure ou égale à 0.01. ». "
      "Les images 3 et 4 sont celles des tests 7 et 4 de l'étape 17, rejoués avec Django 6 contre le conteneur : les captures faites à l'étape 9 portaient le même nom de fichier et ont été écrasées. Le message « Service de prediction indisponible » a aussi été obtenu à l'étape 9 avec uvicorn arrêté (sortie du script de capture)."),
('img', S + 'm_django2_dj6.png', 'Deux autres dossiers : (250, 84, 1, jour) puis (12000, 2, 15, nuit).', 12),
('table', [['Dossier', 'Verdict', 'Probabilité', 'Référence'],
           ['Mme Benali', 'Fraude probable', '0,8899', 'c185ca84'],
           ['250, 84, 1, jour', 'Transaction normale', '0,0', 'a20eff5e'],
           ['12000, 2, 15, nuit', 'Fraude probable', '1,0', 'd43a847b'],
           ['-5', 'refusé par le formulaire', '-', 'aucune'],
           ['API arrêtée', 'Service de prediction indisponible, reessayez plus tard.', '-', 'aucune']]),
('img', S + 'tp11_django_admin_dj6.png', "Administration Django 6, liste des vérifications : trois lignes.", 16),
('img', S + 'tp11_dj6_04_journal_api.png', "Terminal 1 : journal de l'API, trois lignes prediction id= avec les mêmes références.", 15),
('p', "Les références c185ca84, a20eff5e et d43a847b de l'administration sont celles des lignes prediction id= du journal. Le test -5 n'apparaît ni dans l'une ni dans l'autre : Django l'a refusé sans appeler l'API."),

('h1', '6. Partie C : application React Native (étapes 10 à 14)'),
('img', S + 'tp11_15a_mobile.png', "Flutter absent ; node v22.16.0 ; création du projet Expo et installation des dépendances.", 15),
('p', "**Difficulté réelle.** La première commande npx create-expo-app, lancée avec l'option npm prefer-offline pour économiser la connexion lente, a échoué : « No matching version found for expo@~58.1.1 ». Le cache local de npm ne connaissait pas cette version récente. "
      "Le projet était créé mais sans node_modules. Correction : npm install sans cette option (470 paquets en 5 minutes), puis npx expo install react-dom react-native-web (20 paquets en 14 s)."),
('img', S + 'tp11_15b_mobile.png', 'package.json (expo ~58.1.1, react-native 0.88.1, react-native-web 0.21.4) et fichiers écrits.', 13),
('p', "src/config.js contient l'adresse http://localhost:8200 et la clé ; src/service.js est la seule couche qui parle à l'API (AbortController, 8 s, messages 401, 422, 429) ; App.js est l'écran. Le code est celui de la fiche, ports mis à part."),
('h2', '6.1 Couche service testée sans écran (étape 12)'),
('img', S + 'tp11_16_muet.png', 'Terminal 4 : serveur muet sur le port 8298.', 11),
('img', S + 'tp11_17_essai.png', 'node --no-warnings essai.mjs : les cinq situations.', 14),
('table', [['Cas', 'Message obtenu', 'Durée'],
           ['1. dossier Benali', 'fraude=true probabilite=0.8899 version=1.0.0 ref=7d13711f', '239 ms'],
           ['2. montant -5', 'Donnees saisies invalides.', '5 ms'],
           ['3. mauvaise clé', 'Application non autorisee.', '4 ms'],
           ['4. API arrêtée (port 8299)', 'Pas de connexion au service.', '4 ms'],
           ['5. API muette, délai 3 s', 'Le service ne repond pas, reessayez.', '3 017 ms']]),
('h2', "6.2 L'écran à quatre états (étapes 13 et 14)"),
('p', "**Difficulté réelle.** npm run web -- --port 8281 a échoué avec « Invalid project root: ...\\app_mobile\\8281 » : sous PowerShell 5.1, le script npm.ps1 ne transmet pas le séparateur --, et Expo a pris 8281 pour un dossier. Correction : npx expo start --web --port 8281."),
('img', S + 'tp11_18a_expo_erreur.png', "Échec de npm run web -- --port 8281 sous PowerShell.", 13),
('img', S + 'tp11_18_expo_web.png', 'npx expo start --web --port 8281 : bundle web construit en 9,8 s (218 modules).', 13),
('p', "Il n'y a ni téléphone ni émulateur Android sur ce poste. L'application tourne dans Edge (Playwright) avec une fenêtre de 390 x 844 pixels, la taille d'un iPhone 13, comme les captures de la fiche."),
('img', S + 'm_mobile.png', "Les quatre états de l'écran en vue téléphone.", 15),
('p', "Pour capturer l'état 2, le script ralentit le réseau du navigateur de test (latence de 2,5 s par l'émulation réseau de Chrome DevTools) ; la requête part ensuite normalement vers l'API. "
      "État 3 : Fraude probable, 0.8899, modèle 1.0.0, référence 41e5bb42. État 4 : « Donnees saisies invalides. » avec -5, et l'écran reste utilisable."),
('img', S + 'tp11_19_api_journal_mobile.png', "Terminal 1 : OPTIONS /v1/predict 200 (pré-vérification CORS) puis prediction id=41e5bb42.", 15),

('h1', '7. Partie D : API en conteneur et trace (étapes 15 et 16)'),
('p', "uvicorn est arrêté, puis l'image fraude-api:tp11 est construite. Les couches python:3.12-slim et pip install sont reprises du cache (CACHED [2/7] à [4/7]) parce que le requirements.txt est identique à celui du TP 10. Le conteneur publie le port 8000 du conteneur sur le port 8200 du poste."),
('img', S + 'tp11_20_docker.png', 'docker build, docker run -p 8200:8000 --env-file .env, docker ps et prédiction (0.8899).', 15),
('p', "L'application mobile et le site Django ont été réutilisés sans modification : même adresse localhost:8200, et Mme Benali obtient 0,8899 dans les deux."),
('img', S + 'tp11_21_trace.png', 'docker logs fraude-tp11 : référence 659816cd de l\'application, précédée de OPTIONS 200.', 15),
('p', "La vérification Django de cette trace a d'abord été faite pendant la passe Django 5.2 (référence 1dd1553c). Elle a été rejouée avec Django 6.1.3 contre le conteneur relancé : référence 8c5241b5, sans OPTIONS avant."),
('img', S + 'tp11_dj6_05_conteneur.png', 'Conteneur fraude-tp11 relancé pour la passe Django 6.', 13),
('img', S + 'tp11_dj6_06_logs.png', 'docker logs : prediction id=8c5241b5 (Django 6), arrêt et redémarrage du test 4, aucune prédiction pour le -5 du test 7.', 15),
('table', [['Origine', 'Référence affichée', 'Ligne du journal', 'Pré-vérification'],
           ['appel.py', '8f614963', 'prediction id=8f614963 proba=0.8899 duree_ms=52.3', 'non'],
           ['Application (Expo web)', '659816cd', 'prediction id=659816cd proba=0.8899 duree_ms=24.1', 'OPTIONS 200 juste avant'],
           ['Site Django 6', '8c5241b5', 'prediction id=8c5241b5 proba=0.8899 duree_ms=67.8', 'non (serveur à serveur)']]),

('h1', '8. Plan de tests (étape 17)'),
('img', S + 'm_tests_a.png', 'Tests 1 à 4 dans l\'application.', 15),
('img', S + 'm_tests_b.png', 'Tests 5, 6 et 8 dans l\'application.', 15),
('img', S + 'tp11_22_t3_cle.png', 'Test 3 : la clé de src/config.js remplacée par cle-perdue (remise ensuite).', 14),
('img', S + 'tp11_23_t4_stop.png', 'Test 4 : docker stop fraude-tp11.', 12),
('img', S + 'tp11_23b_t4_start.png', 'Test 4 : docker start fraude-tp11 après les vérifications.', 12),
('img', S + 'tp11_24_t5_muet.png', 'Test 5 : port 8200 remplacé par 8298 (serveur muet) dans src/config.js.', 14),
('img', S + 'tp11_25_t6_sanscors.png', 'Test 6 : conteneur sans-cors lancé sans ORIGINES_WEB, toutes les origines refusées.', 14),
('p', "Console du navigateur pendant le test 6 (relevée par Playwright) :"),
('code', "Access to fetch at 'http://localhost:8200/v1/predict' from origin 'http://localhost:8281' has been blocked\n"
         "by CORS policy: Response to preflight request doesn't pass access control check: No\n"
         "'Access-Control-Allow-Origin' header is present on the requested resource.\n"
         "Failed to load resource: net::ERR_FAILED"),
('img', S + 'tp11_25b_t6_logs.png', 'docker logs sans-cors : origines AUCUNE, OPTIONS /v1/predict 400.', 14),
('p', "**Difficulté réelle.** Au premier essai du retour à la normale, verifier_cors.py a été lancé 6 s après docker run et a reçu « Connection aborted » : le conteneur chargeait encore le modèle. "
      "Le script a aussi tourné avec le Python d'un autre projet, la fenêtre de capture ayant été ouverte hors de l'environnement .venv. J'ai rejoué le test 6 en entier dans .venv, en attendant que /health réponde avant de lancer la vérification."),
('img', S + 'tp11_25c_t6_retour.png', 'Retour à la normale : conteneur fraude-tp11 relancé avec --env-file, 8281 et 8282 autorisées.', 14),
('img', S + 'tp11_django_t7_dj6.png', 'Test 7 : Django 6 refuse -5.', 9),
('p', "Les tests 4 (partie Django) et 7 ont été rejoués avec Django 6.1.3 : même message pour le conteneur arrêté, même refus de -5, et aucune ligne POST ni prediction dans docker logs après le refus (figure de la section 7 qui montre 8c5241b5)."),
('table', [['#', 'Test', 'Message attendu', 'Obtenu'],
           ['1', 'Mme Benali', 'verdict, 0.8899, version, référence', 'Fraude probable, 0.8899, 1.0.0, ref 659816cd'],
           ['2', 'montant -5', 'Donnees saisies invalides.', 'identique (API : 422)'],
           ['3', 'mauvaise clé', 'Application non autorisee.', 'identique (API : 401)'],
           ['4', 'conteneur arrêté', 'Pas de connexion / Service indisponible', 'Pas de connexion au service. (ERR_CONNECTION_REFUSED) ; Django : Service de prediction indisponible, reessayez plus tard.'],
           ['5', 'API muette', 'Le service ne repond pas, reessayez.', 'identique, 8,5 s après le clic, bouton grisé pendant l\'attente'],
           ['6', 'sans CORS (web)', 'Pas de connexion au service.', 'identique, « blocked by CORS policy », OPTIONS 400'],
           ['7', 'Django, -5', 'refusé, aucune ligne dans le journal', 'refusé, aucune ligne'],
           ['8', 'mode avion', 'Pas de connexion au service.', 'identique, navigateur mis hors ligne (ERR_INTERNET_DISCONNECTED)']]),
('p', "Le test 8 demande un téléphone en mode avion. Faute de téléphone, le navigateur en vue téléphone a été mis hors ligne par Playwright (set_offline), ce qui coupe le réseau de la page de la même façon. Aucun test n'a produit d'écran blanc ni de bouton bloqué."),

('h1', '9. Livraison (étape 18)'),
('img', S + 'tp11_27_livrer.png', 'git add, aucun fichier .env ni sqlite suivi, fichiers ignorés et règle qui les ignore.', 15),
('p', "Le projet est commité dans C:\\mlops\\tp-mlops (commit 97e2340, puis un second commit « tp11: » pour le passage à Django 6). api/.env, db.sqlite3, admin.env et node_modules ne sont pas suivis. model.pkl n'est pas commité non plus : le .gitignore du projet exclut *.pkl, le modèle étant versionné par DVC depuis le TP 1."),
('p', "Le bonus APK n'a pas été fait : il demande le SDK Android (Android Studio), absent de ce poste."),

('h1', '10. Réponses aux questions'),
('p', "**1. Flask v1 et -5.** Le modèle est une fonction mathématique : il reçoit quatre nombres et renvoie une probabilité, sans notion de montant valide. Une forêt d'arbres classe -5 dans la même feuille que les petits montants, d'où 0,0011. "
      "Les données sont maintenant vérifiées à quatre endroits : les bornes Pydantic de l'API (422), le dictionnaire BORNES de Flask v2, le formulaire Django (min_value, max_value) et, dans le navigateur, les champs number générés par Django. L'application mobile s'appuie sur le 422 de l'API."),
('p', "**2. Flask contre Django à la livraison d'un modèle.** Flask a une copie de model.pkl : chaque nouvelle version oblige à copier le fichier et à redéployer le site, puis chaque autre application qui a sa copie, avec le risque de versions différentes en même temps. "
      "Django appelle l'API : on remplace le modèle une seule fois, dans l'image de l'API, et la nouvelle version_modele apparaît dans les réponses sans toucher au site. En contrepartie, Django dépend du réseau et de la disponibilité de l'API (message « Service de prediction indisponible »)."),
('p', "**3. Les fichiers Django.** models.py décrit la table Verification ; forms.py les champs et leurs bornes ; views.py reçoit la requête, valide le formulaire, appelle l'API et enregistre ; urls.py relie les adresses / et /admin/ aux vues ; admin.py affiche l'historique avec un filtre sur fraude. "
      "La base du site garde les données saisies (montant 1800, ancienneté 30, etc.) avec la date et la référence. Le journal de l'API n'en garde aucune, seulement l'identifiant, la version, la probabilité et la durée : l'API sert plusieurs applications et ne doit pas accumuler de données personnelles, alors que le site de la banque a besoin de son historique et en porte la responsabilité."),
('p', "**4. CORS.** Une page chargée depuis localhost:8281 qui appelle localhost:8200 fait une requête vers une autre origine : le navigateur envoie d'abord un OPTIONS et ne laisse passer la réponse que si l'API renvoie Access-Control-Allow-Origin avec cette origine. "
      "Django appelle l'API depuis son serveur Python, et une application installée sur un téléphone n'est pas une page web : aucun navigateur n'applique la règle. Le journal le montre : OPTIONS 200 avant la prédiction 659816cd, aucun OPTIONS avant 8c5241b5. "
      "Pour une page sur le port 8090 : ajouter http://localhost:8090 à ORIGINES_WEB dans api/.env, redémarrer l'API (ou recréer le conteneur), puis vérifier avec verifier_cors.py."),
('p', "**5. Adresses.** Dans l'émulateur Android, localhost désigne l'émulateur lui-même, pas le poste. 10.0.2.2 est l'alias du poste vu depuis l'émulateur et n'existe nulle part ailleurs : dans Chrome, l'appel attend jusqu'au délai puis échoue. "
      "kIsWeb vaut true dans un navigateur, et config.dart choisit alors localhost. Pour un vrai téléphone, on met l'adresse du poste sur le Wi-Fi : ici http://10.22.8.233:8200."),
('p', "**6. Tester la couche service d'abord.** Les cinq situations se jouent en 3,3 s avec node essai.mjs, sans écran, et chaque message est vérifié isolément. Une erreur trouvée ensuite dans l'écran vient alors de l'écran. "
      "Sans délai au cas 5, fetch attend indéfiniment la réponse du serveur muet : le bouton reste grisé avec l'indicateur de chargement, sans message, et l'utilisateur ne peut rien faire."),
('p', "**7. Les quatre états.** Formulaire (saisie), chargement (enCours), résultat, erreur. Le bouton est désactivé pendant l'appel pour empêcher un double envoi : deux clics feraient deux prédictions, deux lignes de journal et consommeraient deux fois la limite de 60 requêtes par minute."),
('p', "**8. Passage au conteneur sans toucher aux applications.** Le contrat est resté le même (adresse, chemin /v1/predict, en-tête X-API-Key, champs envoyés et renvoyés), et le port 8200 du poste a été conservé par -p 8200:8000. La clé et les origines sont fournies par le même .env au lancement, pas écrites dans le code ni dans l'image."),
('p', "**9. La clé de l'application.** Elle reste secrète dans Django, parce qu'elle est lue sur le serveur et ne part jamais vers le navigateur. Dans une application mobile ou web livrée, elle est dans le paquet et se lit en quelques minutes : elle identifie l'application, elle ne prouve rien. "
      "Pour une application grand public : authentifier l'utilisateur (OAuth 2 / OpenID Connect, jetons de courte durée), faire passer les appels par un serveur intermédiaire qui garde la vraie clé, limiter le débit par utilisateur, et utiliser l'attestation de l'application (Play Integrity, App Attest)."),
('p', "**10. HTTP en clair.** Côté API : un nom de domaine et un certificat TLS (HTTPS), par exemple derrière un reverse proxy, et ORIGINES_WEB limité aux vraies adresses de production. "
      "Côté application : remplacer l'adresse par https://..., retirer android:usesCleartextTraffic=\"true\" du manifeste (garder la permission INTERNET), et ne plus utiliser localhost ni 10.0.2.2."),

('h1', '11. Livrables'),
('liste', ["tp11-projet commité (commits « tp11: ») : api/ sans .env, web_flask/, web_django/ (Django 6.1.3) sans db.sqlite3 ni .venv313, app_mobile/ sans node_modules, muet.py, README.md, .gitignore.",
           "bilan-tp11.md complété : contrat, tableau Flask / Django, plan de tests, trace.",
           "Captures : C:\\mlops\\shots\\tp11 (sites Flask et Django, administration, quatre états mobiles, trace, huit tests).",
           "Commandes rejouées : C:\\mlops\\cmds\\tp11_*.txt ; scripts de capture : C:\\mlops\\tools\\tp11_web.py, tp11_mobile.py, terminal_tp11.ps1.",
           "Image Docker fraude-api:tp11 gardée pour le TP 12.",
           "Guide de relance : TP11-guide-de-lancement.docx.",
           "Non fait : bonus APK (SDK Android absent), test sur téléphone réel."]),
]
construire(blocs, OUT)
