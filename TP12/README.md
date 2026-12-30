# TP 12 : guide de lancement

Plateforme locale amlocal (Azure Machine Learning simulé) : espace de travail, cluster, job d'entraînement, registre de modèles, point de terminaison en ligne avec déploiements bleu et vert.
Projet sur le poste : `C:\mlops\tp-mlops\tp12-projet\amlocal-studio`.

amlocal reproduit Azure Machine Learning sur le poste, sans compte cloud ni carte bancaire. Les commandes et les fichiers YAML sont ceux de la fiche du TP 12 : on tape `amlocal` à la place de `az`. Tout reste sur 127.0.0.1 et les coûts affichés sont simulés.

## Captures

Extraites du compte rendu, prises pendant l'exécution réelle du TP sur le poste.

![Aperçu du job discret_oasis_ozyxt28r dans le studio : chronologie des états, entrées et calcul.](captures/01.png)

*Aperçu du job discret_oasis_ozyxt28r dans le studio : chronologie des états, entrées et calcul.*

![Les deux runs de l'expérience tp12-detection-fraude dans l'interface MLflow de l'espace de travail.](captures/02.png)

*Les deux runs de l'expérience tp12-detection-fraude dans l'interface MLflow de l'espace de travail.*

![Version 2, déploiement vert sans trafic, bascule bleu=90 vert=10 et répartition mesurée sur 200 requêtes.](captures/03.png)

*Version 2, déploiement vert sans trafic, bascule bleu=90 vert=10 et répartition mesurée sur 200 requêtes.*

![Onglet Détails du point de terminaison pendant la bascule : bleu 90 %, vert 10 %.](captures/04.png)

*Onglet Détails du point de terminaison pendant la bascule : bleu 90 %, vert 10 %.*


## 1. Prérequis

| Élément | Version sur ce poste | Vérification |
|---|---|---|
| Python (environnement .venv de amlocal) | 3.13.3 (3.10 minimum) | `python --version` |
| amlocal (Studio ML local) | 1.0.0 | `amlocal version` |
| MLflow | 3.19.0 | `amlocal diagnostic` |
| scikit-learn | 1.10.0 | `amlocal diagnostic` |
| pandas | 3.1.2 | `amlocal diagnostic` |
| Flask (studio web) | 3.1.3 | `amlocal diagnostic` |
| Microsoft Edge (captures, facultatif) | installé avec Windows | `Get-Command msedge` |
| Docker Desktop (facultatif) | non utilisé : exécution « processus » | `docker version` |

### Ports utilisés

| Service | Port | Adresse |
|---|---|---|
| Studio web et API de la plateforme | 8800 | http://127.0.0.1:8800 |
| Serveur MLflow de chaque espace de travail | 5100, 5101... | http://127.0.0.1:5100 |
| Instances des déploiements (bleu, vert) | 8900, 8901... | internes, appelées par le routeur |
| Point de terminaison (adresse d'appel) | 8800 | /endpoints/endpoint-fraude-tp/score |

Vérifier avant de lancer :

```powershell
Get-NetTCPConnection -State Listen | Where-Object { $_.LocalPort -eq 8800 -or ($_.LocalPort -ge 5100 -and $_.LocalPort -le 5110) }
```

Si 8800 est pris : `$env:AMLOCAL_PORT = "8801"` dans les deux terminaux avant toute commande.
Si 5100 est pris par un autre MLflow, amlocal prend le port suivant libre.

## 2. Installer une fois

### 2.1 Décompresser l'archive

L'archive `amlocal-studio.zip` est dans le dossier du cours. La décompresser dans un chemin sans espace :

```powershell
New-Item -ItemType Directory -Force C:\mlops\tp-mlops\tp12-projet | Out-Null
Expand-Archive -Force "C:\Users\achra\Music\DEPLOIMENT D APP INTELLIGENTES\amlocal-studio.zip" -DestinationPath C:\mlops\tp-mlops\tp12-projet
cd C:\mlops\tp-mlops\tp12-projet\amlocal-studio
```

### 2.2 Créer l'environnement et installer les paquets

Le plus simple : double-cliquer sur `1-installer.bat` (3 à 10 minutes, doit finir par « Installation terminée. »). À la main :

```powershell
cd C:\mlops\tp-mlops\tp12-projet\amlocal-studio
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install .
amlocal diagnostic
```

`amlocal diagnostic` doit finir par « Installation correcte ». Une ligne Docker en erreur est sans effet en exécution « processus ».

## 3. Démarrer la plateforme (terminal 1)

Double-cliquer sur `2-demarrer-plateforme.bat`, ou :

```powershell
cd C:\mlops\tp-mlops\tp12-projet\amlocal-studio
.venv\Scripts\Activate.ps1
amlocal start --open
```

Le studio s'ouvre sur http://127.0.0.1:8800. Laisser la fenêtre ouverte toute la séance. Les données de la plateforme sont dans `%USERPROFILE%\.amlocal`.

## 4. Ouvrir le terminal du TP (terminal 2)

Double-cliquer sur `3-terminal-tp.bat`, ou :

```powershell
cd C:\mlops\tp-mlops\tp12-projet\amlocal-studio
.venv\Scripts\Activate.ps1
[Console]::OutputEncoding = [Text.Encoding]::UTF8
cd exemple-tp12
```

Le dossier `exemple-tp12` contient les fichiers de la fiche : conda.yml, env.yml, compute.yml, job.yml, endpoint.yml, deploy-bleu.yml, requete.json, src\pipeline_azure.py et data\transactions.csv (5 000 transactions).

## 5. Rejouer le TP pas à pas (terminal 2)

### 5.1 Connexion

```powershell
amlocal login
amlocal extension add -n ml -y
amlocal account show --query "{abonnement:name, id:id}" -o table
```

Attendu : « Abonnement local (gratuit) ».

### 5.2 Étape 1 : groupe, espace de travail, cluster

```powershell
amlocal group create -n rg-tp-mlops -l westeurope
amlocal ml workspace create -n mlw-tp -g rg-tp-mlops
amlocal ml compute create -n cluster-cpu --type AmlCompute `
  --min-instances 0 --max-instances 2 --size Standard_DS3_v2 -w mlw-tp -g rg-tp-mlops
amlocal configure --defaults workspace=mlw-tp group=rg-tp-mlops
```

Attendu : `provisioning_state` « Succeeded », un serveur MLflow pour l'espace de travail, cluster à 0 nœud allumé.

### 5.3 Étape 2 : données et environnement versionnés

```powershell
amlocal ml data create -n transactions -v 1 --type uri_file --path data/transactions.csv
amlocal ml environment create -f env.yml
amlocal ml data list -o table
```

Attendu : transactions:1 et sklearn-tp:1.

### 5.4 Étape 3 : tester le script en local

```powershell
python src/pipeline_azure.py --data data/transactions.csv
Remove-Item -Recurse mlruns, mlflow.db
```

Attendu : « F1 = 0.8636 ».

### 5.5 Étape 4 : lancer le job sur le cluster

```powershell
amlocal ml job create -f job.yml --stream
```

Attendu : Queued, Starting, Preparing, Running, Completed, puis « F1 = 0.8636 ». Les avertissements « scikit-learn==1.5.* demandé » sont normaux en exécution processus.

### 5.6 Étape 5 : enregistrer le modèle

```powershell
$JOB = amlocal ml job list --query "[0].name" -o tsv
amlocal ml model create -n detection-fraude --type mlflow_model `
  --path azureml://jobs/$JOB/outputs/artifacts/model
amlocal ml model list -o table
```

Attendu : detection-fraude, version 1, avec le nom du job d'origine.

### 5.7 Étape 6 : point de terminaison et déploiement bleu

```powershell
amlocal ml online-endpoint create -f endpoint.yml
amlocal ml online-deployment create -f deploy-bleu.yml --all-traffic
amlocal ml online-endpoint show -n endpoint-fraude-tp --query scoring_uri
```

Attendu : `http://127.0.0.1:8800/endpoints/endpoint-fraude-tp/score` et trafic bleu = 100.

### 5.8 Étape 7 : appeler le point de terminaison

```powershell
amlocal ml online-endpoint invoke -n endpoint-fraude-tp -r requete.json
$CLE = amlocal ml online-endpoint get-credentials -n endpoint-fraude-tp -o tsv --query primaryKey
$URI = amlocal ml online-endpoint show -n endpoint-fraude-tp --query scoring_uri -o tsv
curl.exe -s -X POST $URI -H "Content-Type: application/json" -H "Authorization: Bearer $CLE" -d "@requete.json"
```

Attendu : `[1]` (la transaction de 8 500 la nuit est suspecte). Sous PowerShell 5.1, écrire `curl.exe` et mettre `"@requete.json"` entre guillemets. Avec une mauvaise clé : 401 « Clé absente ou invalide ».

### 5.9 Étape 8 : version 2, déploiement vert, bascule et retour arrière

```powershell
amlocal ml job create -f job.yml --set inputs.max_depth=8 --stream
$JOB2 = amlocal ml job list --query "[0].name" -o tsv
amlocal ml model create -n detection-fraude --type mlflow_model `
  --path azureml://jobs/$JOB2/outputs/artifacts/model
(Get-Content deploy-bleu.yml) -replace 'name: bleu', 'name: vert' `
  -replace 'detection-fraude:1', 'detection-fraude:2' | Set-Content deploy-vert.yml
amlocal ml online-deployment create -f deploy-vert.yml
amlocal ml online-endpoint update -n endpoint-fraude-tp --traffic 'bleu=90 vert=10'
amlocal ml online-endpoint show -n endpoint-fraude-tp --query traffic
amlocal ml online-endpoint update -n endpoint-fraude-tp --traffic 'bleu=100 vert=0'
```

Attendu : F1 = 0.8594 pour la version 2, puis `{"bleu": 90, "vert": 10}`. L'en-tête de réponse `azureml-model-deployment` indique quel déploiement a répondu. Le retour arrière ne redéploie rien : il remet la répartition à 100/0.

### 5.10 Étape 9 : surveillance et coût

```powershell
amlocal ml online-deployment get-logs -n bleu --endpoint endpoint-fraude-tp --lines 30
amlocal costs -o table
```

Dans le studio : Points de terminaison, endpoint-fraude-tp, onglet Surveillance. Menu Coûts pour le coût cumulé.

### 5.11 Étape 10 : supprimer les ressources (obligatoire)

```powershell
amlocal ml online-endpoint delete -n endpoint-fraude-tp --yes
amlocal group delete -n rg-tp-mlops --yes --no-wait
amlocal group list -o table
amlocal costs -o table
```

Attendu : liste des groupes vide, coût par heure à 0.

## 6. Tout rejouer en une commande

Vérifier l'installation (plateforme lancée) :

```powershell
.\parcours-complet.ps1      # depuis exemple-tp12, doit finir par « Parcours terminé : l'installation fonctionne. »
```

Produire les sorties et captures du compte rendu :

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "C:\Users\achra\Music\DEPLOIMENT D APP INTELLIGENTES\TP12\executer-tp12.ps1"
```

Ce script installe amlocal si besoin, démarre la plateforme en arrière-plan si elle ne répond pas, rejoue les étapes 1 à 10 et la question 2 (cluster-min1 avec `--min-instances 1`), compte les réponses bleu et vert sur 200 puis 50 appels, écrit `tp12-projet\sorties\*.txt` et prend les captures dans `tp12-projet\captures\*.png`. Il laisse la plateforme tourner à la fin.
Attention : si la plateforme ne tourne pas, le script efface `%USERPROFILE%\.amlocal` (historique des séances précédentes). Il écrase aussi `sorties` et `captures` : les sauvegarder avant si le compte rendu doit garder les anciennes valeurs.
Le compte rendu se régénère avec `python generer-compte-rendu.py` (dossier TP12 du cours).

## 7. Arrêter

Toujours supprimer le point de terminaison et le groupe avant d'arrêter (5.11).
Plateforme lancée dans le terminal 1 : Ctrl+C. Plateforme lancée en arrière-plan par le script :

```powershell
Get-Process amlocal, python -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "*tp12-projet*" } | Stop-Process
```

Tout reprendre de zéro : arrêter la plateforme, puis `Remove-Item -Recurse -Force "$env:USERPROFILE\.amlocal"`.

## 8. Passer au vrai Azure Machine Learning

Les fichiers YAML ne changent pas. On remplace `amlocal` par `az` :

```powershell
winget install -e --id Microsoft.AzureCLI
az login
az extension add -n ml -y
az account show --query "{abonnement:name, id:id}" -o table
```

Sur Azure, l'étape 10 est indispensable : un point de terminaison managé se facture à l'heure, même sans trafic.

## 9. Problèmes et solutions

| Symptôme | Cause | Solution |
|---|---|---|
| « La plateforme ne répond pas sur http://127.0.0.1:8800 » | terminal 1 fermé | Relancer `2-demarrer-plateforme.bat` ou `amlocal start` |
| « Port 8800 déjà pris » | plateforme déjà lancée, ou autre service | `$env:AMLOCAL_PORT = "8801"` dans les deux terminaux |
| Job Failed : « Paquets absents de votre environnement » | paquet de conda.yml absent du .venv | `pip install` des paquets cités |
| « avertissement : scikit-learn==1.5.* demandé » | exécution processus | Normal, le job continue |
| curl répond par un objet PowerShell | sous PowerShell 5.1, curl est un alias | Écrire `curl.exe` |
| « L'opérateur de splatting @ ne peut pas être utilisé » | `-d @requete.json` sans guillemets | `-d "@requete.json"` |
| « L'exécution de scripts est désactivée » | ExecutionPolicy | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned` |
| Lignes `NativeCommandError` dans sorties\*.txt | PowerShell 5.1 range les messages de progression (stderr) en erreurs | Sans effet, la commande a réussi |
| « Capture 19-calcul-min1 : Edge arrêté après 45 s » | la page Calcul se rafraîchit seule avec un nœud allumé | Normal, capture manquante ; ouvrir la page dans le navigateur |
| Accents illisibles | console en page de code 850 | `[Console]::OutputEncoding = [Text.Encoding]::UTF8` |

## Résultat de la vérification du 30/12/2026

Script `executer-tp12.ps1` rejoué en entier (environ 11 minutes), plateforme démarrée par le script sur 127.0.0.1:8800 :

| Étape | Résultat |
|---|---|
| Installation, connexion, diagnostic | OK, abonnement local, amlocal 1.0.0 |
| Groupe, espace de travail, cluster cluster-cpu | Succeeded, cluster à 0 nœud |
| Données transactions:1, environnement sklearn-tp:1 | créés |
| Test local du script | F1 = 0.8636 |
| Job 1 (rapide_menthe_7nld5m6n) | Completed, F1 = 0.8636 |
| Registre : detection-fraude version 1 puis version 2 | créées à partir des jobs |
| Point de terminaison et déploiement bleu | créés, trafic bleu = 100 |
| Appel (invoke, curl.exe avec la clé) | 200, en-tête `azureml-model-deployment: bleu`, réponse `[1]` |
| Appel avec une mauvaise clé | 401 « Clé absente ou invalide » |
| Appel PowerShell (45 MAD le jour) | réponse 0 |
| Job 2 max_depth=8 (sage_ksar_6ynv3n3c) | Completed, F1 = 0.8594 |
| Bascule 90/10 sur 200 appels | bleu 178, vert 22 |
| Retour arrière 100/0 sur 50 appels | bleu 50 |
| Question 2 : cluster-min1 avec un nœud allumé | créé puis supprimé |
| Suppression | point de terminaison et groupe supprimés, 0 USD par heure, coût simulé total 0,0745 USD |
| Captures du studio | 20 captures ; 19-calcul-min1 manque (Edge arrêté après 45 s, comportement connu) |

Remarques :

- Les lignes `NativeCommandError` des sorties ne sont pas des erreurs (messages de progression).
- Les sorties et captures de ce nouveau passage sont gardées à part dans `C:\mlops\verif\tp12-run-20261230`. Celles de `tp12-projet\sorties` et `captures` ont été remises dans leur état du 24/12 pour rester cohérentes avec le compte rendu (182 / 18 réponses, 0,1294 USD).
- La plateforme a été arrêtée après la vérification. Comme prévu, le script a vidé `%USERPROFILE%\.amlocal` en démarrant.
