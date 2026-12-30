# TP 9 : guide de lancement

Docker et Kubernetes (kind) sur ce poste  
Date : 3 décembre 2026  
Dossier : C:\mlops\tp-mlops\fraude-api  

## Captures

Extraites du compte rendu, prises pendant l'exécution réelle du TP sur le poste.

![kubectl apply puis kubectl get pods -w : ContainerCreating, 0/1 Running, puis 1/1 après 15 s.](captures/01.png)

*kubectl apply puis kubectl get pods -w : ContainerCreating, 0/1 Running, puis 1/1 après 15 s.*

![Page /docs : POST /predict, Try it out avec le dossier de Mme Benali, réponse 200 et probabilité 0,8899.](captures/02.png)

*Page /docs : POST /predict, Try it out avec le dossier de Mme Benali, réponse 200 et probabilité 0,8899.*

![Client dans le cluster pendant 10 s : 105 réponses, 54 et 51 par pod, 0 erreur.](captures/03.png)

*Client dans le cluster pendant 10 s : 105 réponses, 54 et 51 par pod, 0 erreur.*

![Client pendant la mise à jour : v1.0 et v2.0 répondent ensemble pendant 16 s, puis seule v2.0.](captures/04.png)

*Client pendant la mise à jour : v1.0 et v2.0 répondent ensemble pendant 16 s, puis seule v2.0.*


## 1. Ce qui est déjà en place

- Docker Desktop 4.69.0 (moteur 29.4.0), kubectl 1.34.1 fourni par Docker Desktop.
- kind 0.33.0, installé avec winget : rouvrir PowerShell après l'installation pour qu'il soit dans le PATH.
- Le dossier C:\mlops\tp-mlops\fraude-api : api/main.py, api/client.py, models/model.pkl, requirements.txt, Dockerfile, .dockerignore, k8s/.
- L'image fraude-api:1.0, normalement déjà construite. Si docker images fraude-api ne la montre plus (images Docker effacées), la reconstruire avec docker build -t fraude-api:1.0 . (section 3) : environ 5 min le 30/12/2026.
- L'image de nœud kindest/node:v1.32.2. Si elle a été effacée, kind create cluster la télécharge tout seul (environ 400 Mo).

Ports utilisés ici : 8010 pour le conteneur et 8090 pour le tunnel Kubernetes. Les ports 8000, 8001 et 8080 de la fiche sont pris par Airbyte et Airflow.

## 2. Démarrer Docker Desktop

```powershell
explorer.exe "C:\Program Files\Docker\Docker\Docker Desktop.exe"
docker version --format '{{.Server.Version}}'      # doit afficher 29.4.0
```

Laisser Docker Desktop ouvert pendant tout le TP : le fermer arrête le moteur, les conteneurs et le cluster. Le moteur répond en 10 à 60 s.

**Si Docker s'arrête au démarrage avec « removing stale socket ... cannot be accessed by the system »**, renommer les deux dossiers de sockets puis relancer :

```powershell
Get-Process "Docker Desktop",com.docker.backend -ErrorAction SilentlyContinue | Stop-Process -Force
$s = Get-Random
Rename-Item "$env:LOCALAPPDATA\docker-secrets-engine" "docker-secrets-engine.old.$s"
Rename-Item "$env:LOCALAPPDATA\Docker\run" "run.old.$s"
Remove-Item "$env:LOCALAPPDATA\Docker\backend.error.json" -ErrorAction SilentlyContinue
explorer.exe "C:\Program Files\Docker\Docker\Docker Desktop.exe"
```

## 3. Partie A : lancer le service dans Docker

```powershell
cd C:\mlops\tp-mlops\fraude-api
docker images fraude-api                       # fraude-api:1.0 doit etre la
docker run -d --name fraude -p 8010:8000 fraude-api:1.0
```

Attendre 3 à 5 s (chargement du modèle), puis tester :

```powershell
Invoke-RestMethod http://localhost:8010/health
$corps = '{"montant": 1800, "anciennete": 30, "freq_24h": 4, "nuit": 1}'
Invoke-RestMethod -Method Post -Uri http://localhost:8010/predict -ContentType "application/json" -Body $corps
```

Résultat attendu : statut ok, puis fraude True et probabilite 0.8899. La page interactive est sur http://localhost:8010/docs (POST /predict, Try it out, Execute).

Arrêter et supprimer le conteneur :

```powershell
docker stop fraude
docker rm fraude
```

**Reconstruire l'image après une modification du code** (5 s grâce au cache ; 25 min si requirements.txt change, à cause du téléchargement) :

```powershell
docker build -t fraude-api:1.0 .
```

## 4. Partie B : déployer dans Kubernetes

```powershell
kind create cluster --name tp-mlops --image kindest/node:v1.32.2
kubectl get nodes                               # attendre STATUS Ready
kind load docker-image fraude-api:1.0 --name tp-mlops
kubectl apply -f k8s/
kubectl get pods -w                             # Ctrl+C quand les 2 pods sont en 1/1
```

Appeler le service : ouvrir un second terminal pour le tunnel, qui occupe la fenêtre.

```powershell
# terminal 1
kubectl port-forward service/fraude-api 8090:80
# terminal 2
Invoke-RestMethod http://localhost:8090/health
Invoke-RestMethod -Method Post -Uri http://localhost:8090/predict -ContentType "application/json" -Body $corps
```

Le champ hote contient alors le nom d'un pod. Client de test dans le cluster, montée en charge et auto-réparation :

```powershell
kubectl run client --rm -i --restart=Never --image=fraude-api:1.0 -- python api/client.py 10
kubectl scale deployment fraude-api --replicas=4
kubectl delete pod NOM_D_UN_POD
kubectl get pods
kubectl scale deployment fraude-api --replicas=2
```

Mise à jour et retour arrière (après avoir construit et chargé une image 2.0 avec docker build puis kind load) :

```powershell
kubectl set image deployment/fraude-api api=fraude-api:2.0
kubectl rollout status deployment/fraude-api
kubectl rollout history deployment/fraude-api
kubectl rollout undo deployment/fraude-api
```

## 5. Tout arrêter

```powershell
kubectl delete -f k8s/
kind delete cluster --name tp-mlops
docker rm -f fraude 2>$null
```

Garder l'image fraude-api:1.0 et le dossier fraude-api : ils servent aux TP 10 et 12. Ne pas supprimer le cluster airbyte-abctl, qui appartient à un autre projet.

## 6. Problèmes rencontrés sur ce poste

| Symptôme | Cause | Solution |
|---|---|---|
| Docker Desktop se ferme au démarrage | sockets Unix périmés impossibles à supprimer | renommer les deux dossiers (section 2) |
| « port is already allocated » sur 8000 ou 8080 | Airbyte et Airflow utilisent ces ports | ports 8010 et 8090 |
| « The connection was closed unexpectedly » juste après docker run | uvicorn charge encore le modèle | attendre 3 à 5 s |
| docker build bloqué sur pip install | connexion lente (50 Ko/s) | patienter 25 min ; ne pas modifier requirements.txt sans raison |
| Pod en ImagePullBackOff | image absente du nœud kind (kind load interrompu) | refaire kind load, vérifier avec docker exec tp-mlops-control-plane crictl images |
| Pod en CrashLoopBackOff | le service plante au démarrage (ex. mauvais chemin du modèle) | kubectl logs NOM_DU_POD, puis kubectl rollout undo |
| kind introuvable | PATH pas encore rechargé après winget | rouvrir PowerShell |
| pods "client" already exists | client précédent interrompu | kubectl delete pod client |

## Résultat de la vérification du 30/12/2026

Guide rejoué pas à pas sur le poste, Docker Desktop 29.4.0, kind 0.33.0. Noms de conteneurs préfixés verif- pendant la vérification.

### État trouvé au départ

- Docker Desktop était arrêté : relancé avec `explorer.exe "C:\Program Files\Docker\Docker\Docker Desktop.exe"`, moteur 29.4.0 prêt en moins d'une minute, sans le problème de sockets périmés.
- Les images Docker du poste avaient été effacées : ni fraude-api:1.0, ni python:3.12-slim, ni kindest/node:v1.32.2. Aucun cluster kind n'existait.
- Le guide a donc été corrigé (section 1) : reconstruire fraude-api:1.0 si elle manque, kind télécharge lui-même l'image de nœud.

### Ce qui a été lancé

| Étape | Commande | Résultat obtenu |
|---|---|---|
| Image de base | `docker pull python:3.12-slim` | téléchargée en moins d'une minute |
| Image du service | `docker build -t fraude-api:1.0 .` | construite, pip install en 280 s, image 4e5e210418bc (158 Mo) |
| Partie A | `docker run -d --name verif-fraude -p 8010:8000 fraude-api:1.0` | /health répond après 4 s |
| /health | `GET http://127.0.0.1:8010/health` | `{"statut":"ok","version":"1.0","hote":"c5bbaedf4b89"}` |
| /predict | dossier Benali (1800, 30, 4, 1) | `{"fraude":true,"probabilite":0.8899,"version":"1.0","hote":"c5bbaedf4b89"}` |
| /docs | `GET /docs` | HTTP 200 |
| Image de nœud | `docker pull kindest/node:v1.32.2` | 1,49 Go sur le disque |
| Cluster | `kind create cluster --name tp-mlops --image kindest/node:v1.32.2` | créé en 1 min 11 s, nœud tp-mlops-control-plane Ready (v1.32.2) |
| Chargement | `kind load docker-image fraude-api:1.0 --name tp-mlops` | 1 min 29 s |
| Déploiement | `kubectl apply -f k8s/` | 2 pods 1/1 Running en 25 s |
| Tunnel | `kubectl port-forward service/fraude-api 8090:80` | /health et /predict : 0.8899, hote = fraude-api-5fb546d67b-cvwp8 |
| Client interne | `kubectl run client ... python api/client.py 10` | 123 réponses, 0 erreur, réparties sur les 2 pods (65 et 58) |
| Montée en charge | `kubectl scale ... --replicas=4` | 4 pods 1/1 |
| Auto-réparation | `kubectl delete pod fraude-api-5fb546d67b-cvwp8` | un nouveau pod (4jg9r) recréé aussitôt |
| Mise à jour | image 2.0 (copie étiquetée de 1.0), `set image`, `rollout status`, `rollout history`, `rollout undo` | révisions 1 et 2, retour à fraude-api:1.0 sans coupure |
| Arrêt | `kubectl delete -f k8s/`, `kind delete cluster --name tp-mlops` | cluster supprimé, aucun conteneur verif- restant |

### Bilan

TP 9 fonctionne de bout en bout sur le poste. Seule correction : la section 1 du guide, qui supposait les images déjà présentes. L'image fraude-api:1.0 reconstruite est gardée pour les TP 10 et 12 ; l'étiquette de test fraude-api:2.0 a été retirée.
