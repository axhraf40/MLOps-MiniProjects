import sys; sys.path.insert(0, r'C:\mlops\tools')
from rapport import construire

OUT = r'C:\Users\achra\Music\DEPLOIMENT D APP INTELLIGENTES\TP10-guide-de-lancement.docx'
D = r'C:\mlops\tp-mlops\tp10-api'

blocs = [
('titre', ['TP 10 : guide de lancement',
           "Relancer l'API de détection de fraude, ses attaques et ses conteneurs",
           'Poste : Windows 11 Famille, machine « H », session « achra »',
           'Dossier : C:\\mlops\\tp-mlops\\tp10-api',
           'Date : 3 décembre 2026']),

('h1', '1. Prérequis'),
('liste', ["Le projet C:\\mlops\\tp-mlops et son environnement .venv (Python 3.11.16, géré par uv), avec models\\model.pkl (forêt du TP 3, scikit-learn 1.9.1).",
           "Les bibliothèques de l'environnement : fastapi 0.150.0, uvicorn 0.54.0, flask 3.1.3, requests 2.34.2, pytest 9.2.0, httpx2 2.17.0, trustme 1.2.1, python-dotenv 1.2.4.",
           "Docker Desktop démarré (étapes 11 et 15 seulement). Si docker images n'affiche plus python:3.12-slim, la première construction la télécharge (environ 45 Mo).",
           "Quatre fenêtres PowerShell ouvertes dans C:\\mlops\\tp-mlops\\tp10-api : T1 et T2 pour les serveurs, T3 pour les commandes, T4 pour l'espion.",
           "Les ports libres de ce poste : 5000, 8100, 8101, 8443, 9101, 9443, 8181 et 8182."]),
('p', "Les ports 8000, 8001, 8080 et 9000-9001 sont déjà pris sur ce poste par Airbyte, Airflow et MinIO. Ce guide utilise donc 8100 à la place de 8000, 8101 à la place de 8001, 9101 à la place de 9001 et 8181/8182 à la place de 8081/8082."),
('p', "Toutes les adresses utilisent 127.0.0.1 et non localhost : sous Windows, localhost se résout d'abord en ::1 (IPv6), uvicorn n'écoute que sur 127.0.0.1, et chaque nouvelle connexion perd environ 2 secondes avant de se replier sur IPv4."),

('h1', '2. Ouvrir un terminal prêt'),
('p', "À faire dans chacune des quatre fenêtres :"),
('code', "cd C:\\mlops\\tp-mlops\\tp10-api\n"
         "Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned\n"
         "..\\.venv\\Scripts\\Activate.ps1"),
('p', "Vérification : l'invite commence par (.venv) et la commande suivante affiche les versions."),
('code', "pip list 2>$null | Select-String \"^(fastapi|Flask|pytest|trustme|uvicorn) \""),
('p', "Si pytest ou trustme manquent :"),
('code', "pip install fastapi uvicorn flask requests pytest httpx2 trustme python-dotenv"),

('h1', '3. Partie A : Flask contre FastAPI'),
('code', "# T1\nflask --app flask_app run --port 5000\n"
         "# T2\nuvicorn fastapi_app:app --port 8100\n"
         "# T3\npython appel.py POST http://127.0.0.1:5000/predict montant=abc\n"
         "python appel.py POST http://127.0.0.1:8100/predict montant=abc"),
('p', "Résultat attendu : 500 INTERNAL SERVER ERROR et une page HTML pour Flask, 422 Unprocessable Entity et un JSON qui nomme le champ montant pour FastAPI. Sans montant=abc, les deux donnent {\"fraude\":true,\"probabilite\":0.8899}. Arrêter T1 et T2 avec Ctrl+C."),

('h1', '4. Partie B : API, tests et mesures'),
('code', "# T1\nuvicorn api.main:app --port 8100\n"
         "# T3\npython appel.py POST http://127.0.0.1:8100/v1/predict\n"
         "python -m pytest -q"),
('p', "Attendre que T1 affiche « Application startup complete » (5 à 10 s, le temps de charger le modèle) avant le premier appel."),
('p', "Résultat attendu : 200 OK avec probabilite 0.8899, version_modele 1.0.0 et un id_requete ; puis « 5 passed ». La documentation est sur http://127.0.0.1:8100/docs."),
('p', "Mesure du rechargement du modèle (étape 6) :"),
('code', "# T2\nuvicorn api.main_lent:app --port 8101\n"
         "# T3\npython tests/charge.py http://127.0.0.1:8100/v1/predict 200 1\n"
         "python tests/charge.py http://127.0.0.1:8101/v1/predict 200 1"),
('p', "Valeurs obtenues ici : médiane 61,6 ms contre 132,4 ms. Arrêter T2. Mesure avec plusieurs processus (étape 7) :"),
('code', "# T3, serveur T1 à 1 processus\npython tests/charge.py http://127.0.0.1:8100/v1/predict 400 20\n"
         "# T1 : Ctrl+C puis\nuvicorn api.main:app --port 8100 --workers 2\n"
         "# T3\npython tests/charge.py http://127.0.0.1:8100/v1/predict 400 20"),
('p', "Valeurs obtenues ici : 22 req/s avec 1 processus, 48 req/s avec 2. Arrêter T1."),

('h1', '5. Partie C : clé, certificat et deux serveurs'),
('p', "À faire une seule fois. Le fichier .env et le dossier certs ne doivent jamais être commités."),
('code', "python -c \"import secrets; open('.env', 'w').write('API_KEY=' + secrets.token_urlsafe(32))\"\n"
         "New-Item -ItemType Directory -Force certs | Out-Null\n"
         "python -m trustme -d certs"),
('p', "Le fichier api\\brouillon.py est livré dans son état corrigé (debug=False, fin de la section 6). Pour revoir la faille 6 (la trace de 4 804 caractères), remettre debug=True avant de lancer T1 :"),
('code', "(Get-Content api\\brouillon.py) -replace 'debug=False', 'debug=True' | Set-Content -Encoding ascii api\\brouillon.py"),
('code', "# T1 : le brouillon, en HTTP\nuvicorn api.brouillon:app --port 8101\n"
         "# T2 : la version sécurisée, en HTTPS\n"
         "uvicorn api.main_securisee:app --port 8443 --env-file .env --ssl-certfile certs/server.pem --ssl-keyfile certs/server.key\n"
         "# T3\n$CLE = (Get-Content .env).Split(\"=\")[1]\n"
         "python appel.py GET https://127.0.0.1:8443/health\n"
         "python appel.py POST https://127.0.0.1:8443/v1/predict --cle $CLE\n"
         "python appel.py POST http://127.0.0.1:8101/v1/predict --cle admin"),
('p', "Résultat attendu : T2 affiche « Loading environment from '.env' » puis « Uvicorn running on https://127.0.0.1:8443 » ; T3 reçoit trois réponses 200 avec 0.8899."),

('h1', '6. Les attaques'),
('code', "# Pratique 1, T4 puis T3\npython attaques/espion.py 9101 8101\npython appel.py POST http://127.0.0.1:9101/v1/predict --cle admin\n"
         "# T4 : Ctrl+C puis\npython attaques/espion.py 9443 8443\npython appel.py POST https://127.0.0.1:9443/v1/predict --cle $CLE\n"
         "# Pratique 2\npython attaques/deviner_cle.py http://127.0.0.1:8101/v1/predict\npython attaques/deviner_cle.py https://127.0.0.1:8443/v1/predict\n"
         "# Pratique 4\npython attaques/entrees_piegees.py http://127.0.0.1:8101/v1/predict admin\npython attaques/entrees_piegees.py https://127.0.0.1:8443/v1/predict $CLE\n"
         "# Pratique 6 (avant la pratique 5, sinon la version sécurisée répond 429)\n"
         "python attaques/provoquer_erreur.py http://127.0.0.1:8101/v1/predict admin\npython attaques/provoquer_erreur.py https://127.0.0.1:8443/v1/predict $CLE\n"
         "# Pratique 5\npython attaques/inonder.py http://127.0.0.1:8101/v1/predict admin 100\npython attaques/inonder.py https://127.0.0.1:8443/v1/predict $CLE 100"),
('table', [['Attaque', 'Brouillon (8101)', 'Version sécurisée (8443)'],
           ['Espion', 'X-API-Key: admin et le dossier en clair', 'octets chiffrés 16 03 01 ..., 17 03 03 ...'],
           ['Dictionnaire', "CLE TROUVEE en 11 essais : 'admin'", 'echec : aucune des 14 cles'],
           ['Entrées piégées', '3 réponses 200 absurdes, 3 erreurs 500', '6 réponses 422'],
           ['montant = abc', 'HTTP 500, 4 804 caractères de trace (debug=True), 21 caractères après correction', 'HTTP 422, 151 caractères'],
           ['100 requêtes', '100 x 200', 'environ 60 x 200 puis 429']]),
('p', "Correction de la faille 6 : remplacer debug=True par debug=False puis relancer T1."),
('code', "(Get-Content api\\brouillon.py) -replace 'debug=True', 'debug=False' | Set-Content -Encoding ascii api\\brouillon.py"),

('h1', '7. Les conteneurs (pratiques 3 et 7)'),
('p', "Noms propres à ce TP pour ne pas toucher aux images fraude-api:* du TP 9 : images fraude-api-tp10:mauvais et fraude-api-tp10:securisee, conteneurs tp10-mauvais et tp10-securisee. Le requirements.txt est celui du TP 9 (fastapi 0.162.0, pandas 3.1.0) : Docker réutilise alors la couche pip déjà construite."),
('code', "docker build -f Dockerfile.mauvais -t fraude-api-tp10:mauvais .\n"
         "docker build -t fraude-api-tp10:securisee .\n"
         "docker history --no-trunc fraude-api-tp10:mauvais | Select-String API_KEY\n"
         "docker run --rm fraude-api-tp10:mauvais printenv API_KEY\n"
         "docker run -d --name tp10-mauvais -p 8181:8000 fraude-api-tp10:mauvais\n"
         "docker run -d --name tp10-securisee -p 8182:8000 --env-file .env fraude-api-tp10:securisee\n"
         "python appel.py POST http://127.0.0.1:8182/v1/predict --cle $CLE\n"
         "docker exec tp10-mauvais whoami\n"
         "docker exec tp10-mauvais touch models/modele_pirate.pkl\n"
         "docker exec tp10-securisee whoami\n"
         "docker exec tp10-securisee touch models/modele_pirate.pkl"),
('p', "Résultat attendu : la clé k3y-ex3mple-2026 sort de l'image mauvaise, rien de l'image sécurisée ; root et un fichier créé dans le conteneur mauvais, app et « Permission denied » dans le conteneur sécurisé ; 200 OK et 0.8899 sur le port 8182."),
('p', "La première construction télécharge environ 80 Mo de paquets Python (scipy 35 Mo, numpy 16 Mo, scikit-learn 9 Mo, pandas 12 Mo). Sur ce poste, à 50-70 ko/s, elle a pris environ 25 minutes. Les suivantes réutilisent le cache et prennent quelques secondes."),

('h1', '8. Arrêter et nettoyer'),
('code', "# T1, T2, T4 : Ctrl+C\n"
         "docker rm -f tp10-mauvais tp10-securisee\n"
         "docker rmi fraude-api-tp10:mauvais\n"
         "git -C .. status --short tp10-api"),
('p', "L'image fraude-api-tp10:securisee et le dossier tp10-api sont gardés pour les TP 11 et 12. git status ne doit montrer ni .env ni certs. Pour retrouver un serveur resté ouvert :"),
('code', "Get-NetTCPConnection -State Listen -LocalPort 5000,8100,8101,8443,9101,9443 | Select-Object LocalPort, OwningProcess\n"
         "Stop-Process -Id <PID>"),
('p', "Ne pas arrêter Docker Desktop ni les autres conteneurs du poste (Airbyte, Airflow, MinIO, n8n, Postgres, Redis, Qdrant, Temporal)."),

('h1', '9. Problèmes rencontrés'),
('table', [['Symptôme', 'Cause', 'Solution'],
           ['Connection refused juste après uvicorn', 'le modèle (8 Mo) se charge encore', 'attendre « Application startup complete »'],
           ['Le port 8100 reste occupé après --workers 2', 'processus enfants restés ouverts quand le parent est tué sans Ctrl+C', 'Get-NetTCPConnection -LocalPort 8100 puis Stop-Process sur chaque PID'],
           ['Chaque appel à localhost prend 2,7 s', 'localhost donne ::1 en premier, uvicorn écoute sur 127.0.0.1', 'utiliser 127.0.0.1 dans les URL'],
           ['Port 8000 ou 8001 déjà pris', 'Airbyte (abctl) écoute sur 8000, MinIO sur 9000-9001', 'ports 8100, 8101, 9101, 8181, 8182'],
           ['re.error: unterminated character set', "une barre oblique inverse perdue en recopiant [/\\\\] dans provoquer_erreur.py", 'remettre r"site-packages[/\\\\](\\w+)"'],
           ['429 au lieu de 422 sur la version sécurisée', 'la limite de 60 requêtes par minute est atteinte après inonder.py', "attendre une minute, ou lancer provoquer_erreur.py avant inonder.py"],
           ["KeyError: 'API_KEY'", "--env-file .env oublié, ou .env absent du dossier courant", 'relancer T2 depuis tp10-api avec --env-file .env'],
           ['SSLError certificate verify failed', 'certs recréé après le lancement de T2', 'relancer T2'],
           ['Conflict. The container name is already in use', 'conteneur d\'un essai précédent', 'docker rm -f tp10-mauvais tp10-securisee'],
           ['Docker ne répond plus', 'socket périmé de Docker Desktop', "renommer %LOCALAPPDATA%\\docker-secrets-engine et %LOCALAPPDATA%\\Docker\\run, supprimer backend.error.json, relancer Docker Desktop.exe"]]),
]
construire(blocs, OUT)
