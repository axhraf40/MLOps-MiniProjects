import sys; sys.path.insert(0, r'C:\mlops\tools')
from rapport import construire
S = r'C:\mlops\shots\tp11\\'
OUT = r'C:\Users\achra\Music\DEPLOIMENT D APP INTELLIGENTES\TP11-guide-de-lancement.docx'

blocs = [
('titre', ['TP 11 : guide de lancement',
           'API de fraude, sites Flask et Django, application React Native',
           'Poste Windows 11 « H », session « achra »',
           'Dossier : C:\\mlops\\tp-mlops\\tp11-projet',
           '3 décembre 2026']),

('h1', '1. Prérequis'),
('table', [['Élément', 'Version sur ce poste', 'Vérification'],
           ['Python (environnement du cours)', '3.11, C:\\mlops\\tp-mlops\\.venv', 'python --version'],
           ['FastAPI, uvicorn, python-dotenv, requests', 'FastAPI 0.162, uvicorn 0.54', "python -c \"import fastapi, uvicorn, dotenv, requests\""],
           ['Flask', '3.1.3', 'python -m flask --version'],
           ['Python 3.13 (pour Django 6)', '3.13.3, environnement tp11-projet\\.venv313', 'py -0'],
           ['Django (dans .venv313)', '6.1.3', 'python -m django --version'],
           ['Node.js et npm', '22.16.0 et 10.9.2', 'node -v'],
           ['Docker Desktop (pour la partie conteneur)', '29.4.0', 'docker version'],
           ['Edge ou Chrome', 'Edge', 'pour ouvrir les pages']]),
('p', "Le fichier api\\.env n'est pas dans Git. S'il manque, le recréer (étape 2.1). Ne jamais arrêter Docker Desktop ni les autres conteneurs du poste (Airbyte, Airflow, MinIO, n8n)."),
('h2', 'Ports utilisés sur ce poste'),
('table', [['Service', 'Port', 'Adresse'],
           ['API (uvicorn ou conteneur fraude-tp11)', '8200', 'http://localhost:8200/docs'],
           ['Site Flask', '5000', 'http://localhost:5000'],
           ['Site Django', '8280', 'http://localhost:8280 et /admin/'],
           ['Application React Native (Expo web)', '8281', 'http://localhost:8281'],
           ['Serveur muet (tests)', '8298', '-']]),
('p', "Les ports 8000, 8001, 8080 et 9000-9001 de la fiche sont pris par d'autres services. Avant de lancer, vérifier que les ports sont libres :"),
('code', "Get-NetTCPConnection -State Listen | Where-Object { 8200,5000,8280,8281,8298 -contains $_.LocalPort }"),
('p', "Aucune ligne : tout est libre. Une ligne : un ancien serveur tourne encore (voir la section 7)."),

('h1', '2. Préparer une fois'),
('h2', '2.1 Fichier api\\.env'),
('code', "cd C:\\mlops\\tp-mlops\\tp11-projet\\api\n"
         "python -c \"open('.env', 'w', newline='\\n').write('API_KEY=cle-app-mobile-tp11\\nORIGINES_WEB=http://localhost:8281,http://localhost:8282\\n')\"\n"
         "Get-Content .env"),
('h2', '2.2 Modèle'),
('p', "api\\models\\model.pkl n'est pas dans Git (règle *.pkl). S'il manque :"),
('code', "Copy-Item C:\\mlops\\tp-mlops\\tp10-api\\models\\model.pkl C:\\mlops\\tp-mlops\\tp11-projet\\api\\models\\"),
('h2', '2.3 Dépendances'),
('code', "cd C:\\mlops\\tp-mlops; .venv\\Scripts\\Activate.ps1\n"
         "pip install flask\n"
         "cd tp11-projet\\app_mobile\n"
         "npm install                # 470 paquets, environ 5 min sur ce poste\n"
         "npx expo install react-dom react-native-web"),
('p', "Si l'activation est refusée : Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned, puis relancer Activate.ps1. "
      "Ne pas utiliser npm install --prefer-offline : le cache local ne connaît pas expo 58.1.1 et l'installation échoue (ETARGET)."),
('h2', '2.4 Environnement Python 3.13 et base Django'),
('p', "Django 6.1.3 demande Python 3.12 ou plus ; l'environnement du cours est en 3.11. Le site Django a donc son propre environnement, à créer une fois :"),
('code', "cd C:\\mlops\\tp-mlops\\tp11-projet\n"
         "py -3.13 -m venv .venv313\n"
         ".venv313\\Scripts\\Activate.ps1\n"
         "pip install django==6.1.3 python-dotenv requests\n"
         "python -m django --version        # 6.1.3"),
('p', "Puis, dans ce même terminal (.venv313 activé) :"),
('code', "cd C:\\mlops\\tp-mlops\\tp11-projet\\web_django\n"
         "python manage.py migrate\n"
         "python manage.py createsuperuser      # compte prof, mot de passe au choix"),
('p', "Sur ce poste, le compte prof existe déjà ; son mot de passe est dans web_django\\admin.env (fichier local, non commité)."),

('h1', "3. Lancer l'API (terminal 1)"),
('p', "Chaque terminal commence par : cd C:\\mlops\\tp-mlops; .venv\\Scripts\\Activate.ps1"),
('h2', '3.1 Avec uvicorn'),
('code', "cd C:\\mlops\\tp-mlops\\tp11-projet\\api\n"
         "uvicorn api.main:app --host 0.0.0.0 --port 8200 --env-file .env --no-use-colors"),
('img', S + 'tp11_03_api_demarrage.png', "Démarrage attendu : la ligne « origines web autorisees (CORS) » liste 8281 et 8282.", 15),
('h2', '3.2 Ou dans le conteneur'),
('code', "cd C:\\mlops\\tp-mlops\\tp11-projet\\api\n"
         "docker build -t fraude-api:tp11 .\n"
         "docker run -d --name fraude-tp11 -p 8200:8000 --env-file .env fraude-api:tp11\n"
         "docker ps --filter name=fraude-tp11"),
('p', "Attendre 10 à 15 secondes que le modèle soit chargé avant le premier appel. Ne pas lancer uvicorn et le conteneur ensemble : ils utilisent le même port 8200."),
('h2', '3.3 Vérifier'),
('code', "cd C:\\mlops\\tp-mlops\\tp11-projet\\api\n"
         "python appel.py GET http://localhost:8200/health\n"
         "python appel.py POST http://localhost:8200/v1/predict --cle cle-app-mobile-tp11\n"
         "python verifier_cors.py"),
('img', S + 'tp11_04_verif.png', 'Résultat attendu : 200, probabilité 0.8899, 8281 et 8282 autorisées, 9999 refusée.', 15),

('h1', '4. Lancer le site Flask (terminal 3)'),
('code', "cd C:\\mlops\\tp-mlops\\tp11-projet\n"
         "flask --app web_flask/app run --port 5000"),
('p', "Ouvrir http://localhost:5000 et cliquer sur Verifier : « Fraude probable : probabilite 0.8899 ». Avec -5 : « Valeur hors bornes : montant ». Flask n'a pas besoin de l'API. Il doit être lancé depuis tp11-projet, sinon model.pkl n'est pas trouvé."),

('h1', '5. Lancer le site Django (terminal 3)'),
('p', "L'API (section 3) doit tourner. Ce terminal utilise .venv313, pas l'environnement du cours."),
('code', "cd C:\\mlops\\tp-mlops\\tp11-projet\n"
         ".venv313\\Scripts\\Activate.ps1\n"
         "cd web_django\n"
         "python manage.py runserver 8280"),
('p', "Ouvrir http://localhost:8280, cocher « Operation de nuit », Verifier : « Fraude probable : probabilite 0,8899 - modele 1.0.0, reference ... ». "
      "Historique : http://localhost:8280/admin/, compte prof, puis « Verifications »."),
('img', S + 'tp11_dj6_03_runserver.png', 'Démarrage attendu : Django version 6.1.3, serveur sur 127.0.0.1:8280.', 15),
('img', S + 'tp11_django_admin_dj6.png', "Administration Django : une ligne par vérification, avec la référence de l'API.", 15),

('h1', "6. Lancer l'application React Native (terminal 3)"),
('p', "L'API (section 3) doit tourner avec ORIGINES_WEB contenant http://localhost:8281."),
('code', "cd C:\\mlops\\tp-mlops\\tp11-projet\\app_mobile\n"
         "npx expo start --web --port 8281"),
('p', "Ne pas écrire npm run web -- --port 8281 : sous PowerShell 5.1, l'option n'est pas transmise et Expo répond « Invalid project root ». "
      "Ouvrir http://localhost:8281. Pour une vue téléphone dans Edge : F12, puis le bouton d'émulation d'appareil (Ctrl+Maj+M), iPhone 13 ou 390 x 844."),
('img', S + 'tp11_mob_3_resultat.png', 'Écran attendu après Verifier : Fraude probable, 0.8899, modèle et référence.', 6),
('h2', '6.1 Tester la couche service sans écran'),
('code', "# terminal 4\n"
         "cd C:\\mlops\\tp-mlops\\tp11-projet\n"
         "python muet.py\n"
         "# terminal 2\n"
         "cd C:\\mlops\\tp-mlops\\tp11-projet\\app_mobile\n"
         "node --no-warnings essai.mjs"),
('p', "Résultat attendu : 0.8899, puis « Donnees saisies invalides. », « Application non autorisee. », « Pas de connexion au service. » et « Le service ne repond pas, reessayez. » après 3 s."),
('h2', '6.2 Sur un téléphone (non testé sur ce poste)'),
('p', "Dans src\\config.js, remplacer localhost par l'adresse Wi-Fi du poste (10.22.8.233 le 3 décembre ; à revérifier avec ipconfig), lancer npx expo start et scanner le code QR avec Expo Go. Le pare-feu Windows doit autoriser Python sur le réseau privé."),

('h1', '7. Arrêter'),
('code', "# uvicorn, Flask, Django, Expo, serveur muet : Ctrl+C dans leur terminal\n"
         "docker rm -f fraude-tp11          # si l'API tourne en conteneur\n"
         "# garder l'image fraude-api:tp11 : elle sert au TP 12"),
('p', "Si un port reste occupé après la fermeture d'une fenêtre :"),
('code', "Get-NetTCPConnection -LocalPort 8200 -State Listen | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }"),

('h1', '8. Problèmes rencontrés et solutions'),
('table', [['Symptôme', 'Cause', 'Solution'],
           ['KeyError: \'API_KEY\' au lancement de l\'API ou de Django', 'api\\.env absent, ou API lancée hors du dossier api', 'Section 2.1 ; lancer depuis tp11-projet\\api avec --env-file .env'],
           ['« origines web autorisees (CORS) : AUCUNE »', 'API lancée sans --env-file .env', 'Relancer avec --env-file .env'],
           ['« blocked by CORS policy » dans la console, « Pas de connexion au service. »', 'origine de la page absente de ORIGINES_WEB', 'Ajouter l\'origine dans .env, redémarrer l\'API, python verifier_cors.py'],
           ['Codes [32mINFO[0m dans la fenêtre', 'console sans couleurs ANSI', 'Ajouter --no-use-colors à uvicorn'],
           ['« port is already allocated » (docker)', 'uvicorn ou un ancien conteneur tient le port 8200', 'Arrêter uvicorn ; docker rm -f fraude-tp11 sans-cors'],
           ['Connection aborted juste après docker run', 'le conteneur charge encore le modèle', 'Attendre 10 à 15 s, réessayer /health'],
           ['npm error notarget expo@~58.1.1', 'npm --prefer-offline avec un cache ancien', 'npm install sans --prefer-offline'],
           ['Invalid project root ...\\8281', 'npm run web -- --port sous PowerShell 5.1', 'npx expo start --web --port 8281'],
           ['Service de prediction indisponible (Django)', 'API arrêtée ou mauvais port', 'Lancer l\'API sur 8200 ; API_URL dans settings.py'],
           ['pip ne trouve pas django 6 (ou installe 5.2)', 'environnement en Python 3.11 ; Django 6 demande 3.12 ou plus', 'Activer tp11-projet\\.venv313 (Python 3.13) avant pip et manage.py'],
           ['ModuleNotFoundError: No module named \'django\'', 'terminal avec l\'environnement du cours au lieu de .venv313', '.venv313\\Scripts\\Activate.ps1'],
           ['flutter n\'est pas reconnu', 'SDK Flutter non installé', 'Parcours React Native utilisé à la place'],
           ['Flask répond 404 sur / ou s\'arrête seul', 'un autre programme du poste écoute aussi sur le port 5000', 'Vérifier le port 5000 (section 1), ou lancer avec --port 5050']]),
]
construire(blocs, OUT)
