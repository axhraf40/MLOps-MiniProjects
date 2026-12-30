# TP 11 - Projet fraude : modele + API REST + applications web et mobile

Ports de ce poste (les ports de la fiche 8000, 8080, 8081, 8082, 8998 sont pris ou
reserves a d'autres TP) : API 8200, Flask 5000, Django 8280, Expo web 8281,
Flutter web 8282 (non utilise), serveur muet 8298, "API arretee" 8299.

## API (dossier api/, port 8200)
    cd api
    uvicorn api.main:app --host 0.0.0.0 --port 8200 --env-file .env
ou dans un conteneur :
    docker build -t fraude-api:tp11 api
    docker run -d --name fraude-tp11 -p 8200:8000 --env-file api/.env fraude-api:tp11
Le fichier api/.env (non commite) contient API_KEY et ORIGINES_WEB : les pages web
autorisees a appeler l'API, separees par des virgules (8281 Expo, 8282 Flutter web).
    API_KEY=cle-app-mobile-tp11
    ORIGINES_WEB=http://localhost:8281,http://localhost:8282
Apres toute modification de .env : redemarrer l'API. Verification : python verifier_cors.py

## Applications web (depuis ce dossier)
    Flask  (modele dans le site) : flask --app web_flask/app run --port 5000
    Django 6.1.3 (appelle l'API, Python 3.13, environnement .venv313) :
        py -3.13 -m venv .venv313 ; .venv313\Scripts\Activate.ps1
        pip install django==6.1.3 python-dotenv requests
                                   cd web_django ; python manage.py migrate
                                   python manage.py runserver 8280
    Historique Django            : http://localhost:8280/admin/ (python manage.py createsuperuser)

## Application mobile
Parcours choisi : React Native (Expo SDK 58) : app_mobile/ (Flutter n'est pas installe sur ce poste)
Adresse et cle de l'API : app_mobile/src/config.js
    cd app_mobile ; npm install ; npx expo start --web --port 8281
    (npm run web -- --port 8281 ne passe pas l'option sous PowerShell 5.1)
    Essai sans ecran : python muet.py (terminal 4) puis node --no-warnings essai.mjs

## Contrat
POST /v1/predict, en-tete X-API-Key
envoi    : {montant, anciennete, freq_24h, nuit}
reponse  : {fraude, probabilite, version_modele, id_requete}
Test : Mme Benali (1800, 30, 4, 1) -> probabilite 0.8899

## Ports
8200 API   5000 Flask   8280 Django   8281 Expo web   8282 Flutter web   8298 serveur muet
