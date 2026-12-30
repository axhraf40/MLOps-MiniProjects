# TP 10 : guide de lancement

Relancer l'API de détection de fraude, ses attaques et ses conteneurs  
Poste : Windows 11 Famille, machine « H », session « achra »  
Dossier : C:\mlops\tp-mlops\tp10-api  
Date : 3 décembre 2026  

## Captures

Extraites du compte rendu, prises pendant l'exécution réelle du TP sur le poste.

![Espion devant le brouillon : la requête de 287 octets est lisible, avec X-API-Key: admin et le dossier de la cliente.](captures/01.png)

*Espion devant le brouillon : la requête de 287 octets est lisible, avec X-API-Key: admin et le dossier de la cliente.*

![Espion devant la version sécurisée : quatre paquets chiffrés (1 513, 80, 286 et 83 octets), le client reçoit pourtant 0,8899.](captures/02.png)

*Espion devant la version sécurisée : quatre paquets chiffrés (1 513, 80, 286 et 83 octets), le client reçoit pourtant 0,8899.*

![Page /docs générée à partir des schémas : trois routes et quatre schémas.](captures/03.png)

*Page /docs générée à partir des schémas : trois routes et quatre schémas.*

![docker history et printenv donnent k3y-ex3mple-2026 pour l'image mauvaise, rien pour l'image sécurisée (printenv sort avec le code 1).](captures/04.png)

*docker history et printenv donnent k3y-ex3mple-2026 pour l'image mauvaise, rien pour l'image sécurisée (printenv sort avec le code 1).*


## 1. Prérequis

- Le projet C:\mlops\tp-mlops et son environnement .venv (Python 3.11.16, géré par uv), avec models\model.pkl (forêt du TP 3, scikit-learn 1.9.1).
- Les bibliothèques de l'environnement : fastapi 0.150.0, uvicorn 0.54.0, flask 3.1.3, requests 2.34.2, pytest 9.2.0, httpx2 2.17.0, trustme 1.2.1, python-dotenv 1.2.4.
- Docker Desktop démarré (étapes 11 et 15 seulement). Si docker images n'affiche plus python:3.12-slim, la première construction la télécharge (environ 45 Mo).
- Quatre fenêtres PowerShell ouvertes dans C:\mlops\tp-mlops\tp10-api : T1 et T2 pour les serveurs, T3 pour les commandes, T4 pour l'espion.
- Les ports libres de ce poste : 5000, 8100, 8101, 8443, 9101, 9443, 8181 et 8182.

Les ports 8000, 8001, 8080 et 9000-9001 sont déjà pris sur ce poste par Airbyte, Airflow et MinIO. Ce guide utilise donc 8100 à la place de 8000, 8101 à la place de 8001, 9101 à la place de 9001 et 8181/8182 à la place de 8081/8082.

Toutes les adresses utilisent 127.0.0.1 et non localhost : sous Windows, localhost se résout d'abord en ::1 (IPv6), uvicorn n'écoute que sur 127.0.0.1, et chaque nouvelle connexion perd environ 2 secondes avant de se replier sur IPv4.

## 2. Ouvrir un terminal prêt

À faire dans chacune des quatre fenêtres :

```powershell
cd C:\mlops\tp-mlops\tp10-api
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
..\.venv\Scripts\Activate.ps1
```

Vérification : l'invite commence par (.venv) et la commande suivante affiche les versions.

```powershell
pip list 2>$null | Select-String "^(fastapi|Flask|pytest|trustme|uvicorn) "
```

Si pytest ou trustme manquent :

```powershell
pip install fastapi uvicorn flask requests pytest httpx2 trustme python-dotenv
```

## 3. Partie A : Flask contre FastAPI

```powershell
# T1
flask --app flask_app run --port 5000
# T2
uvicorn fastapi_app:app --port 8100
# T3
python appel.py POST http://127.0.0.1:5000/predict montant=abc
python appel.py POST http://127.0.0.1:8100/predict montant=abc
```

Résultat attendu : 500 INTERNAL SERVER ERROR et une page HTML pour Flask, 422 Unprocessable Entity et un JSON qui nomme le champ montant pour FastAPI. Sans montant=abc, les deux donnent {"fraude":true,"probabilite":0.8899}. Arrêter T1 et T2 avec Ctrl+C.

## 4. Partie B : API, tests et mesures

```powershell
# T1
uvicorn api.main:app --port 8100
# T3
python appel.py POST http://127.0.0.1:8100/v1/predict
python -m pytest -q
```

Attendre que T1 affiche « Application startup complete » (5 à 10 s, le temps de charger le modèle) avant le premier appel.

Résultat attendu : 200 OK avec probabilite 0.8899, version_modele 1.0.0 et un id_requete ; puis « 5 passed ». La documentation est sur http://127.0.0.1:8100/docs.

Mesure du rechargement du modèle (étape 6) :

```powershell
# T2
uvicorn api.main_lent:app --port 8101
# T3
python tests/charge.py http://127.0.0.1:8100/v1/predict 200 1
python tests/charge.py http://127.0.0.1:8101/v1/predict 200 1
```

Valeurs obtenues ici : médiane 61,6 ms contre 132,4 ms. Arrêter T2. Mesure avec plusieurs processus (étape 7) :

```powershell
# T3, serveur T1 à 1 processus
python tests/charge.py http://127.0.0.1:8100/v1/predict 400 20
# T1 : Ctrl+C puis
uvicorn api.main:app --port 8100 --workers 2
# T3
python tests/charge.py http://127.0.0.1:8100/v1/predict 400 20
```

Valeurs obtenues ici : 22 req/s avec 1 processus, 48 req/s avec 2. Arrêter T1.

## 5. Partie C : clé, certificat et deux serveurs

À faire une seule fois. Le fichier .env et le dossier certs ne doivent jamais être commités.

```powershell
python -c "import secrets; open('.env', 'w').write('API_KEY=' + secrets.token_urlsafe(32))"
New-Item -ItemType Directory -Force certs | Out-Null
python -m trustme -d certs
```

Le fichier api\brouillon.py est livré dans son état corrigé (debug=False, fin de la section 6). Pour revoir la faille 6 (la trace de 4 804 caractères), remettre debug=True avant de lancer T1 :

```powershell
(Get-Content api\brouillon.py) -replace 'debug=False', 'debug=True' | Set-Content -Encoding ascii api\brouillon.py
```

```powershell
# T1 : le brouillon, en HTTP
uvicorn api.brouillon:app --port 8101
# T2 : la version sécurisée, en HTTPS
uvicorn api.main_securisee:app --port 8443 --env-file .env --ssl-certfile certs/server.pem --ssl-keyfile certs/server.key
# T3
$CLE = (Get-Content .env).Split("=")[1]
python appel.py GET https://127.0.0.1:8443/health
python appel.py POST https://127.0.0.1:8443/v1/predict --cle $CLE
python appel.py POST http://127.0.0.1:8101/v1/predict --cle admin
```

Résultat attendu : T2 affiche « Loading environment from '.env' » puis « Uvicorn running on https://127.0.0.1:8443 » ; T3 reçoit trois réponses 200 avec 0.8899.

## 6. Les attaques

```powershell
# Pratique 1, T4 puis T3
python attaques/espion.py 9101 8101
python appel.py POST http://127.0.0.1:9101/v1/predict --cle admin
# T4 : Ctrl+C puis
python attaques/espion.py 9443 8443
python appel.py POST https://127.0.0.1:9443/v1/predict --cle $CLE
# Pratique 2
python attaques/deviner_cle.py http://127.0.0.1:8101/v1/predict
python attaques/deviner_cle.py https://127.0.0.1:8443/v1/predict
# Pratique 4
python attaques/entrees_piegees.py http://127.0.0.1:8101/v1/predict admin
python attaques/entrees_piegees.py https://127.0.0.1:8443/v1/predict $CLE
# Pratique 6 (avant la pratique 5, sinon la version sécurisée répond 429)
python attaques/provoquer_erreur.py http://127.0.0.1:8101/v1/predict admin
python attaques/provoquer_erreur.py https://127.0.0.1:8443/v1/predict $CLE
# Pratique 5
python attaques/inonder.py http://127.0.0.1:8101/v1/predict admin 100
python attaques/inonder.py https://127.0.0.1:8443/v1/predict $CLE 100
```

| Attaque | Brouillon (8101) | Version sécurisée (8443) |
|---|---|---|
| Espion | X-API-Key: admin et le dossier en clair | octets chiffrés 16 03 01 ..., 17 03 03 ... |
| Dictionnaire | CLE TROUVEE en 11 essais : 'admin' | echec : aucune des 14 cles |
| Entrées piégées | 3 réponses 200 absurdes, 3 erreurs 500 | 6 réponses 422 |
| montant = abc | HTTP 500, 4 804 caractères de trace (debug=True), 21 caractères après correction | HTTP 422, 151 caractères |
| 100 requêtes | 100 x 200 | environ 60 x 200 puis 429 |

Correction de la faille 6 : remplacer debug=True par debug=False puis relancer T1.

```powershell
(Get-Content api\brouillon.py) -replace 'debug=True', 'debug=False' | Set-Content -Encoding ascii api\brouillon.py
```

## 7. Les conteneurs (pratiques 3 et 7)

Noms propres à ce TP pour ne pas toucher aux images fraude-api:* du TP 9 : images fraude-api-tp10:mauvais et fraude-api-tp10:securisee, conteneurs tp10-mauvais et tp10-securisee. Le requirements.txt est celui du TP 9 (fastapi 0.162.0, pandas 3.1.0) : Docker réutilise alors la couche pip déjà construite.

```powershell
docker build -f Dockerfile.mauvais -t fraude-api-tp10:mauvais .
docker build -t fraude-api-tp10:securisee .
docker history --no-trunc fraude-api-tp10:mauvais | Select-String API_KEY
docker run --rm fraude-api-tp10:mauvais printenv API_KEY
docker run -d --name tp10-mauvais -p 8181:8000 fraude-api-tp10:mauvais
docker run -d --name tp10-securisee -p 8182:8000 --env-file .env fraude-api-tp10:securisee
python appel.py POST http://127.0.0.1:8182/v1/predict --cle $CLE
docker exec tp10-mauvais whoami
docker exec tp10-mauvais touch models/modele_pirate.pkl
docker exec tp10-securisee whoami
docker exec tp10-securisee touch models/modele_pirate.pkl
```

Résultat attendu : la clé k3y-ex3mple-2026 sort de l'image mauvaise, rien de l'image sécurisée ; root et un fichier créé dans le conteneur mauvais, app et « Permission denied » dans le conteneur sécurisé ; 200 OK et 0.8899 sur le port 8182.

La première construction télécharge environ 80 Mo de paquets Python (scipy 35 Mo, numpy 16 Mo, scikit-learn 9 Mo, pandas 12 Mo). Sur ce poste, à 50-70 ko/s, elle a pris environ 25 minutes. Les suivantes réutilisent le cache et prennent quelques secondes.

## 8. Arrêter et nettoyer

```powershell
# T1, T2, T4 : Ctrl+C
docker rm -f tp10-mauvais tp10-securisee
docker rmi fraude-api-tp10:mauvais
git -C .. status --short tp10-api
```

L'image fraude-api-tp10:securisee et le dossier tp10-api sont gardés pour les TP 11 et 12. git status ne doit montrer ni .env ni certs. Pour retrouver un serveur resté ouvert :

```powershell
Get-NetTCPConnection -State Listen -LocalPort 5000,8100,8101,8443,9101,9443 | Select-Object LocalPort, OwningProcess
Stop-Process -Id <PID>
```

Ne pas arrêter Docker Desktop ni les autres conteneurs du poste (Airbyte, Airflow, MinIO, n8n, Postgres, Redis, Qdrant, Temporal).

## 9. Problèmes rencontrés

| Symptôme | Cause | Solution |
|---|---|---|
| Connection refused juste après uvicorn | le modèle (8 Mo) se charge encore | attendre « Application startup complete » |
| Le port 8100 reste occupé après --workers 2 | processus enfants restés ouverts quand le parent est tué sans Ctrl+C | Get-NetTCPConnection -LocalPort 8100 puis Stop-Process sur chaque PID |
| Chaque appel à localhost prend 2,7 s | localhost donne ::1 en premier, uvicorn écoute sur 127.0.0.1 | utiliser 127.0.0.1 dans les URL |
| Port 8000 ou 8001 déjà pris | Airbyte (abctl) écoute sur 8000, MinIO sur 9000-9001 | ports 8100, 8101, 9101, 8181, 8182 |
| re.error: unterminated character set | une barre oblique inverse perdue en recopiant [/\\] dans provoquer_erreur.py | remettre r"site-packages[/\\](\w+)" |
| 429 au lieu de 422 sur la version sécurisée | la limite de 60 requêtes par minute est atteinte après inonder.py | attendre une minute, ou lancer provoquer_erreur.py avant inonder.py |
| KeyError: 'API_KEY' | --env-file .env oublié, ou .env absent du dossier courant | relancer T2 depuis tp10-api avec --env-file .env |
| SSLError certificate verify failed | certs recréé après le lancement de T2 | relancer T2 |
| Conflict. The container name is already in use | conteneur d'un essai précédent | docker rm -f tp10-mauvais tp10-securisee |
| Docker ne répond plus | socket périmé de Docker Desktop | renommer %LOCALAPPDATA%\docker-secrets-engine et %LOCALAPPDATA%\Docker\run, supprimer backend.error.json, relancer Docker Desktop.exe |

## Résultat de la vérification du 30/12/2026

Guide rejoué pas à pas sur le poste avec l'environnement C:\mlops\tp-mlops\.venv (Python 3.11.16, fastapi 0.150.0, uvicorn 0.54.0, Flask 3.1.3, pytest 9.2.0, trustme 1.2.1, requests 2.34.2). Les fichiers .env et certs existaient déjà : ils n'ont pas été recréés. Conteneurs nommés verif-tp10-mauvais et verif-tp10-securisee pendant la vérification.

### Partie A : Flask contre FastAPI

| Appel | Résultat obtenu |
|---|---|
| Flask, montant=abc | `500 INTERNAL SERVER ERROR` et une page HTML |
| FastAPI, montant=abc | `422 Unprocessable Entity`, `"loc":["body","montant"]`, float_parsing |
| Flask et FastAPI, dossier normal | `200 OK {"fraude":true,"probabilite":0.8899}` |

### Partie B : API, tests et mesures

| Étape | Résultat obtenu |
|---|---|
| `POST /v1/predict` | `200 OK {"fraude":true,"probabilite":0.8899,"version_modele":"1.0.0","id_requete":"74431bd4"}` |
| `python -m pytest -q` | `5 passed, 1 warning` (avertissement venu du greffon dash, sans effet) |
| charge.py 200 1, api.main | 16 req/s, médiane 45,7 ms |
| charge.py 200 1, api.main_lent | 6 req/s, médiane 165,7 ms |
| charge.py 400 20, 1 processus | 12 req/s |
| charge.py 400 20, --workers 2 | 25 req/s |

Les débits sont plus bas que ceux du 3 décembre (22 et 48 req/s) car une construction Docker tournait en même temps ; le rapport reste le même : deux processus doublent le débit, le rechargement du modèle à chaque appel multiplie la médiane par 3,6.

Remarque : le premier appel lancé 8 s après uvicorn a reçu « connection refused », le modèle n'était pas encore chargé. Le guide indique maintenant d'attendre « Application startup complete ».

### Partie C et attaques

| Étape | Brouillon (8101) | Version sécurisée (8443) |
|---|---|---|
| Lancement | 200, 0.8899 avec la clé admin | « Loading environment from '.env' », « Uvicorn running on https://127.0.0.1:8443 », /health et /v1/predict en 200 |
| Espion (9101 et 9443) | `X-API-Key: admin` et le corps JSON lisibles | octets `16 03 01 05 e4 ...` puis `17 03 03 ...` |
| deviner_cle.py | `CLE TROUVEE en 11 essais : 'admin'` | `echec : aucune des 14 cles n'a fonctionne` |
| entrees_piegees.py | 3 réponses 200 absurdes, 3 erreurs 500 | 6 réponses 422 |
| provoquer_erreur.py, debug=True | HTTP 500, 4 804 caractères : chemin brouillon.py ligne 22, bibliothèques anyio, fastapi, pandas, sklearn, starlette | HTTP 422, 151 caractères |
| provoquer_erreur.py, debug=False | HTTP 500, 21 caractères (Internal Server Error) | |
| inonder.py 100 | 100 x 200 en 5,3 s | 60 x 200 puis 40 x 429 |

Le fichier api\brouillon.py était déjà dans l'état corrigé (debug=False) : il a fallu remettre debug=True pour revoir la faille 6, puis il a été remis à debug=False. Le guide le précise maintenant (section 5). Le journal du brouillon contient bien la clé en clair (faille 8, 101 lignes `cle=admin`).

### Conteneurs (pratiques 3 et 7)

| Étape | Résultat obtenu |
|---|---|
| Construction des deux images | 8 s et 5 s : la couche pip est reprise du cache de fraude-api:1.0 (même requirements.txt) |
| `docker history` de l'image mauvaise | `ENV API_KEY=k3y-ex3mple-2026` |
| `printenv API_KEY` dans l'image mauvaise | `k3y-ex3mple-2026` |
| `docker history` de l'image sécurisée | aucune ligne API_KEY |
| `POST http://127.0.0.1:8182/v1/predict` (sécurisée, --env-file .env) | `200 OK`, probabilite 0.8899 |
| whoami / touch dans le conteneur mauvais | `root`, fichier models/modele_pirate.pkl créé |
| whoami / touch dans le conteneur sécurisé | `app`, `Permission denied` |

### Arrêt

Serveurs arrêtés par PID (Get-NetTCPConnection puis Stop-Process), y compris deux processus enfants de `--workers 2` restés sur le port 8100. Conteneurs supprimés, image fraude-api-tp10:mauvais supprimée, fraude-api-tp10:securisee gardée. `git status` ne montre ni .env, ni certs, ni logs (ignorés par tp10-api/.gitignore).

### Bilan

TP 10 fonctionne de bout en bout. Corrections du guide : état livré de brouillon.py (debug=False) et commande pour revoir la faille 6, attente du chargement du modèle, image python:3.12-slim pouvant être absente, port 8100 retenu par les processus enfants.
