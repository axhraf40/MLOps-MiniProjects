# TP 11 : guide de lancement

API de détection de fraude (FastAPI), site Flask, site Django 6 et application React Native (Expo).
Projet sur le poste : `C:\mlops\tp-mlops\tp11-projet`.

## Captures

Extraites du compte rendu, prises pendant l'exécution réelle du TP sur le poste.

![Site Django 6 : Mme Benali, -5 bloqué par le navigateur, -5 refusé par Django, API arrêtée.](captures/01.png)

*Site Django 6 : Mme Benali, -5 bloqué par le navigateur, -5 refusé par Django, API arrêtée.*

![Site Flask : Mme Benali, -5 et « abc » avec la version 1, puis -5 avec la version 2.](captures/02.png)

*Site Flask : Mme Benali, -5 et « abc » avec la version 1, puis -5 avec la version 2.*

![Les quatre états de l'écran en vue téléphone.](captures/03.png)

*Les quatre états de l'écran en vue téléphone.*

![Administration Django 6, liste des vérifications : trois lignes.](captures/04.png)

*Administration Django 6, liste des vérifications : trois lignes.*


## 1. Prérequis

| Élément | Version sur ce poste | Vérification |
|---|---|---|
| Python (environnement du cours) | 3.11, `C:\mlops\tp-mlops\.venv` | `python --version` |
| FastAPI, uvicorn, python-dotenv, requests | FastAPI 0.162, uvicorn 0.54 | `python -c "import fastapi, uvicorn, dotenv, requests"` |
| Flask | 3.1.3 | `python -m flask --version` |
| Python 3.13 (pour Django 6) | 3.13.3, `tp11-projet\.venv313` | `py -0` |
| Django (dans .venv313) | 6.1.3 | `python -m django --version` |
| Node.js et npm | 22.16.0 et 10.9.2 | `node -v` |
| Docker Desktop (partie conteneur, facultatif) | 29.4.0 | `docker version` |

### Ports utilisés

| Service | Port | Adresse |
|---|---|---|
| API (uvicorn ou conteneur fraude-tp11) | 8200 | http://127.0.0.1:8200/docs |
| Site Flask | 5000 | http://127.0.0.1:5000 |
| Site Django | 8280 | http://127.0.0.1:8280 et /admin/ |
| Application React Native (Expo web) | 8281 | http://localhost:8281 |
| Serveur muet (tests) | 8298 | - |

Les ports 8000, 8001, 8080 et 9001 sont pris par d'autres services du poste. Vérifier avant de lancer :

```powershell
Get-NetTCPConnection -State Listen | Where-Object { 8200,5000,8280,8281,8298 -contains $_.LocalPort }
```

Aucune ligne : tout est libre.

## 2. Préparer une fois

### 2.1 Fichier api\.env (non versionné)

```powershell
cd C:\mlops\tp-mlops\tp11-projet\api
python -c "open('.env', 'w', newline='\n').write('API_KEY=cle-app-mobile-tp11\nORIGINES_WEB=http://localhost:8281,http://localhost:8282\n')"
```

`ORIGINES_WEB` liste les pages web autorisées à appeler l'API (CORS). Le site Django lit le même fichier.

### 2.2 Modèle

`api\models\model.pkl` (8 Mo) n'est pas versionné. S'il manque :

```powershell
Copy-Item C:\mlops\tp-mlops\tp10-api\models\model.pkl C:\mlops\tp-mlops\tp11-projet\api\models\
```

### 2.3 Dépendances

```powershell
cd C:\mlops\tp-mlops; .venv\Scripts\Activate.ps1
pip install flask
cd tp11-projet\app_mobile
npm install                 # 470 paquets, environ 5 min
npx expo install react-dom react-native-web
```

Ne pas utiliser `npm install --prefer-offline` (erreur ETARGET sur expo 58.1.1).

### 2.4 Environnement Python 3.13 et base Django

Django 6.1.3 demande Python 3.12 ou plus :

```powershell
cd C:\mlops\tp-mlops\tp11-projet
py -3.13 -m venv .venv313
.venv313\Scripts\Activate.ps1
pip install django==6.1.3 python-dotenv requests
cd web_django
python manage.py migrate
python manage.py createsuperuser      # compte prof, mot de passe au choix
```

## 3. Lancer l'API (terminal 1)

```powershell
cd C:\mlops\tp-mlops; .venv\Scripts\Activate.ps1
cd tp11-projet\api
uvicorn api.main:app --host 127.0.0.1 --port 8200 --env-file .env --no-use-colors
```

Au démarrage, la ligne « origines web autorisees (CORS) » doit lister 8281 et 8282.
Attendre quelques secondes (chargement du modèle) avant le premier appel.

Variante conteneur (ne pas lancer en même temps qu'uvicorn, même port) :

```powershell
docker build -t fraude-api:tp11 .
docker run -d --name fraude-tp11 -p 8200:8000 --env-file .env fraude-api:tp11
```

Vérifier (terminal 2) :

```powershell
cd C:\mlops\tp-mlops\tp11-projet\api
python appel.py GET http://127.0.0.1:8200/health
python appel.py POST http://127.0.0.1:8200/v1/predict --cle cle-app-mobile-tp11
python verifier_cors.py
```

Attendu : `{"statut":"ok","modele_charge":true}`, probabilité 0.8899, origines 8281 et 8282 autorisées, 9999 refusée.

Contrat : `POST /v1/predict`, en-tête `X-API-Key`, envoi `{montant, anciennete, freq_24h, nuit}`, réponse `{fraude, probabilite, version_modele, id_requete}`.

## 4. Lancer le site Flask (terminal 3)

```powershell
cd C:\mlops\tp-mlops\tp11-projet
flask --app web_flask/app run --port 5000
```

Ouvrir http://127.0.0.1:5000, saisir 1800 / 30 / 4 / 1 et cliquer sur Verifier : « Fraude probable : probabilite 0.8899 ».
Avec un montant de -5 : « Valeur hors bornes : montant ». Flask charge le modèle lui-même et n'a pas besoin de l'API. Il doit être lancé depuis `tp11-projet`.

## 5. Lancer le site Django (terminal 3)

L'API (section 3) doit tourner.

```powershell
cd C:\mlops\tp-mlops\tp11-projet
.venv313\Scripts\Activate.ps1
cd web_django
python manage.py runserver 8280
```

Ouvrir http://127.0.0.1:8280, cocher « Operation de nuit », Verifier : « Fraude probable : probabilite 0,8899 - modele 1.0.0, reference ... ».
Historique : http://127.0.0.1:8280/admin/, compte prof, puis « Verifications ».

## 6. Lancer l'application React Native (terminal 4)

L'API doit tourner avec `ORIGINES_WEB` contenant `http://localhost:8281`.

```powershell
cd C:\mlops\tp-mlops\tp11-projet\app_mobile
npx expo start --web --port 8281
```

Ouvrir http://localhost:8281 (et non 127.0.0.1, qui n'est pas dans `ORIGINES_WEB`). Vue téléphone dans Edge : F12 puis Ctrl+Maj+M.
Ne pas écrire `npm run web -- --port 8281` : sous PowerShell 5.1 l'option n'est pas transmise.
Adresse et clé de l'API : `app_mobile\src\config.js` (ou `$env:EXPO_PUBLIC_API_URL`).

### 6.1 Tester la couche service sans écran

```powershell
# terminal 4
cd C:\mlops\tp-mlops\tp11-projet
python muet.py
# terminal 2
cd C:\mlops\tp-mlops\tp11-projet\app_mobile
node --no-warnings essai.mjs
```

Attendu : 0.8899, puis « Donnees saisies invalides. », « Application non autorisee. », « Pas de connexion au service. » et « Le service ne repond pas, reessayez. » après 3 s.

### 6.2 Sur un téléphone (non testé)

Dans `src\config.js`, remplacer localhost par l'adresse Wi-Fi du poste (`ipconfig`), lancer `npx expo start` et scanner le code QR avec Expo Go. Le pare-feu doit autoriser Python sur le réseau privé.

## 7. Arrêter

Ctrl+C dans chaque terminal. `docker rm -f fraude-tp11` si l'API tourne en conteneur (garder l'image fraude-api:tp11, elle sert au TP 12).
Si un port reste occupé :

```powershell
Get-NetTCPConnection -LocalPort 8200 -State Listen | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
```

## 8. Problèmes rencontrés et solutions

| Symptôme | Cause | Solution |
|---|---|---|
| `KeyError: 'API_KEY'` (API ou Django) | api\.env absent, ou API lancée hors du dossier api | Section 2.1 ; lancer depuis tp11-projet\api avec `--env-file .env` |
| « origines web autorisees (CORS) : AUCUNE » | API lancée sans `--env-file .env` | Relancer avec `--env-file .env` |
| « blocked by CORS policy », « Pas de connexion au service. » | origine de la page absente de ORIGINES_WEB | Ajouter l'origine dans .env, redémarrer l'API, `python verifier_cors.py` |
| Codes `[32mINFO[0m` dans la fenêtre | console sans couleurs ANSI | `--no-use-colors` |
| « port is already allocated » (docker) | uvicorn ou un ancien conteneur tient le port 8200 | Arrêter uvicorn ; `docker rm -f fraude-tp11` |
| Connection refused juste après le lancement | le modèle est encore en chargement | Attendre quelques secondes, refaire /health |
| `npm error notarget expo@~58.1.1` | `npm --prefer-offline` avec un cache ancien | `npm install` sans `--prefer-offline` |
| `Invalid project root ...\8281` | `npm run web -- --port` sous PowerShell 5.1 | `npx expo start --web --port 8281` |
| « Service de prediction indisponible » (Django) | API arrêtée ou mauvais port | Lancer l'API sur 8200 ; `API_URL` dans settings.py |
| pip ne trouve pas django 6 | environnement en Python 3.11 | Activer `.venv313` (Python 3.13) |
| `No module named 'django'` | mauvais environnement activé | `.venv313\Scripts\Activate.ps1` |
| Flask répond 404 sur / ou s'arrête seul | un autre programme du poste écoute aussi sur 5000 | Vérifier le port 5000, ou lancer avec `--port 5050` |

## Résultat de la vérification du 30/12/2026

Vérification refaite en suivant ce guide, tout en 127.0.0.1 :

| Élément | Commande | Résultat |
|---|---|---|
| API /health | `python appel.py GET http://127.0.0.1:8200/health` | 200, `{"statut":"ok","modele_charge":true}` |
| API /v1/predict (Mme Benali 1800, 30, 4, 1) | `python appel.py POST ... --cle cle-app-mobile-tp11` | 200, fraude true, probabilité 0.8899, modèle 1.0.0 |
| CORS | `python verifier_cors.py` | 8281 et 8282 autorisées (200), 9999 refusée (400) |
| Site Flask | GET puis POST du formulaire sur 5000 | 200, « Fraude probable : probabilite 0.8899 » ; -5 donne « Valeur hors bornes : montant » |
| Site Django 6.1.3 | GET, puis POST avec jeton CSRF sur 8280 | 200, « Fraude probable : probabilite 0,8899 - modele 1.0.0, reference ... » ; /admin/login/ répond 200 |
| Couche service React Native | `python muet.py` puis `node --no-warnings essai.mjs` | les 5 cas attendus (0.8899, données invalides, clé refusée, API arrêtée, délai de 3 s) |
| Expo web | `npx expo start --web --port 8281 --offline` | page 200, bundle web compilé (1,7 Mo) sans erreur |

Remarques :

- Le premier appel /health, envoyé juste après le lancement, a échoué (connexion refusée) : l'API chargeait encore le modèle. Le second appel est passé.
- Au premier lancement, le site Flask a répondu 404 puis s'est arrêté : un autre programme du poste utilisait aussi le port 5000. Relancé quand le port était libre, il fonctionne. Ligne ajoutée au tableau des problèmes.
- `node_modules` était déjà installé : `npm install` n'a pas été rejoué (réseau lent). Expo a été lancé avec `--offline` pour éviter la vérification des versions en ligne.
- Tous les processus lancés pour la vérification ont été arrêtés ensuite.
