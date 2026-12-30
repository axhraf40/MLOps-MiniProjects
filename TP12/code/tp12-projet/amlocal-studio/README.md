# Studio ML local (`amlocal`)

Une plateforme ML « managée » **qui tourne sur la machine de l'étudiant**, pour faire le **TP 12** sans abonnement cloud, sans carte bancaire et sans risque de facture.

Elle reproduit le parcours d'Azure Machine Learning avec des outils open source :

- groupes de ressources et espaces de travail ;
- clusters de calcul ;
- données et environnements versionnés ;
- jobs décrits en YAML ;
- registre de modèles ;
- points de terminaison avec clés et répartition du trafic bleu/vert ;
- surveillance des appels ;
- gestion des coûts.

On la pilote de deux façons, qui agissent sur les mêmes ressources :

- **en ligne de commande**, avec les **mêmes commandes et les mêmes fichiers YAML que le TP 12** : il suffit de remplacer `az` par `amlocal` ;
- par un **studio web** sur http://127.0.0.1:8800, organisé comme un studio ML managé.

> Rien n'est facturé. Les coûts affichés sont **simulés** à partir des prix de catalogue réels. Le compteur continue de tourner même quand la plateforme est arrêtée : un point de terminaison oublié « coûte » comme dans le cloud. La leçon est la même, sans perdre un dirham.

| Dans le cloud | Ici | Outil open source |
|---|---|---|
| Groupe de ressources, espace de travail | Dossier géré par la plateforme | Flask + SQLite |
| Cluster de calcul (0 à N nœuds, libération après inactivité) | Nœuds simulés, avec leur coût | Python |
| `az ml data create`, `environment create` | Données copiées et versionnées (`nom:version`) | stockage local |
| Job YAML, journaux, métriques | Même YAML, exécuté en processus ou en conteneur | MLflow Tracking, Docker |
| Registre de modèles | Registre MLflow de l'espace de travail | MLflow Registry |
| Point de terminaison managé, clé, bleu/vert | Serveur de modèle + routeur à clé qui répartit le trafic | MLflow serve, Flask |
| Monitoring, Cost Management | Pages « Surveillance » et « Coûts » | — |

---

## 1. Installation

Il faut **Python 3.10 ou plus récent** et environ 1 Go d'espace disque. **Docker** est facultatif (voir la section 5).

**Le plus simple : les scripts d'installation** (détails dans [INSTALLATION.md](INSTALLATION.md))

- **Windows** : double-cliquez sur `1-installer.bat`, puis `2-demarrer-plateforme.bat` (terminal 1) et `3-terminal-tp.bat` (terminal 2, environnement déjà activé).
- **Linux / macOS** : `bash installer.sh`, puis `bash demarrer.sh`.

L'installeur trouve Python, crée `.venv`, installe les paquets et lance `amlocal diagnostic`. On peut le relancer sans risque.

**Installation manuelle — Linux / macOS**

```bash
cd amlocal-studio
python3 -m venv .venv
source .venv/bin/activate
pip install .
amlocal diagnostic
```

**Installation manuelle — Windows (PowerShell)**

```powershell
cd amlocal-studio
py -m venv .venv
.venv\Scripts\Activate.ps1      # si refusé : Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
pip install .
amlocal diagnostic
```

`amlocal diagnostic` vérifie Python, les paquets, Docker et le port 8800. Il doit finir par « Installation correcte ».

## 2. Démarrer

Il faut **deux terminaux**, tous deux avec l'environnement virtuel activé.

- **Terminal 1 — la plateforme** (laissez-le ouvert pendant toute la séance) :

  ```bash
  amlocal start --open        # ouvre le studio dans le navigateur
  ```

- **Terminal 2 — vos commandes**, celles du TP 12 avec `amlocal` à la place de `az` :

  ```bash
  amlocal group create -n rg-tp-mlops -l westeurope
  ```

Arrêter la plateforme : `Ctrl+C` dans le terminal 1. Tout est conservé et vous reprenez là où vous en étiez à la séance suivante. Si des déploiements existent encore à l'arrêt, un avertissement le rappelle.

## 3. Le TP 12 avec `amlocal`

Suivez la fiche du TP 12 **telle quelle**, en remplaçant `az` par `amlocal`. Les fichiers `conda.yml`, `env.yml`, `job.yml`, `endpoint.yml`, `deploy-bleu.yml` et `requete.json` ne changent pas. Le dossier `exemple-tp12/` les contient, avec le script et les données.

Ce qui diffère, étape par étape :

| Étape du TP 12 | Avec `amlocal` |
|---|---|
| Installation : `az login`, `az extension add -n ml` | `amlocal login` ne demande rien. `amlocal extension add -n ml -y` est accepté mais n'a aucun effet. |
| 1. Groupe, workspace, cluster | Identique. Le workspace se crée en quelques secondes, avec son propre serveur MLflow. |
| 2. Données, environnement | Identique. Voir la section 5 pour l'usage de `conda.yml`. |
| 3. Test local du script | Identique : c'est le même script. |
| 4. `job create --stream` | Identique. Un nœud démarre en 8 s au lieu de plusieurs minutes. Les états `Queued → Starting → Preparing → Running → Completed` sont affichés. |
| 5. `model create --path azureml://jobs/NOM/outputs/artifacts/model` | Identique. |
| 6. Endpoint et déploiement `--all-traffic` | Identique. L'adresse d'appel est `http://127.0.0.1:8800/endpoints/NOM/score` et non une URL publique en https. |
| 7. `invoke`, `get-credentials`, `curl` ou `Invoke-RestMethod` | Identique. Même format `{"input_data": ...}`, même en-tête `Authorization: Bearer CLE`. La réponse vaut `[1]`. |
| 8. Bleu/vert : `update --traffic 'bleu=90 vert=10'` | Identique. La réponse indique le déploiement qui a répondu dans l'en-tête `azureml-model-deployment`. |
| 9. Monitoring et Cost Management | Studio → *Points de terminaison* → onglet **Surveillance** (requêtes, latence moyenne et p95, taux d'erreur). Menu **Coûts**, ou `amlocal costs`. |
| 10. Suppression | Identique : `amlocal ml online-endpoint delete …` puis `amlocal group delete -n rg-tp-mlops --yes --no-wait`. |

**Vérifier une installation en 1 minute** (la plateforme doit tourner) :

```bash
cd exemple-tp12 && bash parcours-complet.sh                                     # Linux / macOS
powershell -ExecutionPolicy Bypass -File exemple-tp12\parcours-complet.ps1      # Windows
```

### Commandes disponibles

```
amlocal start | diagnostic | login | account show | configure --defaults | costs | runtime process|docker
amlocal group           create | list | show | exists | delete
amlocal ml workspace    create | list | show | delete
amlocal ml compute      create | list | show | update | delete | start | stop | list-nodes
amlocal ml data         create | list | show
amlocal ml environment  create | list | show
amlocal ml job          create (--stream, --set) | list | show | stream | cancel
amlocal ml model        create | list | show
amlocal ml online-endpoint    create | list | show | update (--traffic) | delete | invoke | get-credentials | regenerate-keys
amlocal ml online-deployment  create (--all-traffic) | list | show | delete | get-logs
```

Les options habituelles fonctionnent :

- `-o table|json|tsv|yaml|none` pour le format de sortie ;
- `--query` (JMESPath), par exemple `--query scoring_uri` ;
- `-w`, `-g` et les valeurs par défaut posées avec `configure --defaults` ;
- `--yes` et `--no-wait`.

Chaque commande a son aide : `amlocal ml job create -h`.

Les erreurs de YAML sont signalées comme sur la plateforme managée, avec une suggestion. Par exemple : `min_instance : champ inconnu (vouliez-vous dire « min_instances » ?)`, ou `instance_count : entier attendu`.

## 4. Le studio web

http://127.0.0.1:8800 — un sélecteur d'espace de travail en haut, un menu à gauche :

- **Groupes et espaces** : création et suppression.
- **Données** : versions, aperçu du CSV, envoi d'un fichier.
- **Environnements** : `conda.yml`, image de base.
- **Calcul** : clusters et instances, nœuds allumés en temps réel (démarrage, occupé, inactif, délai avant libération) et prix par nœud.
- **Jobs** : liste avec les métriques, puis pour chaque job :
  - aperçu et chronologie des états ;
  - métriques et paramètres ;
  - journaux en direct ;
  - sorties, avec un bouton **Enregistrer le modèle** ;
  - définition YAML ;
  - lien vers l'interface MLflow.
- **Modèles** : versions, job d'origine, signature, déploiements qui l'utilisent.
- **Points de terminaison** :
  - *Détails* : déploiements et réglage du trafic au pourcentage ;
  - *Tester* : requête pré-remplie avec l'exemple du modèle ;
  - *Consommer* : clés, extraits Python et curl ;
  - *Journaux* ;
  - *Surveillance*.
- **Coûts** :
  - coût cumulé, crédit restant (100 $ simulés), coût par heure, projection sur un mois ;
  - coût par jour, détail par ressource, grille de prix.
- **Paramètres** : choix de l'exécution (processus ou Docker).

Un bandeau orange rappelle sur chaque page les ressources « facturées » en ce moment et leur coût par jour.

## 5. Exécution : processus ou Docker

| | **Processus Python** (par défaut) | **Docker** |
|---|---|---|
| Prérequis | rien de plus | Docker Desktop (Windows, macOS) ou Docker Engine (Linux), démarré |
| Environnement d'un job | votre Python actuel. Les écarts avec `conda.yml` sont **signalés** dans le journal (« scikit-learn==1.5.* demandé, 1.9.1 installé »). Un paquet absent fait échouer le job avec la commande `pip install` à lancer. | une **image construite depuis `conda.yml`** (versions exactes), une seule fois par version d'environnement. Une image de base `mcr.microsoft.com/azureml/...` est remplacée par `python:X.Y-slim`. |
| Déploiement | `mlflow models serve` dans un processus par instance | une image par modèle (`requirements.txt` du modèle), un conteneur par instance |
| Premier lancement | quelques secondes | quelques minutes (téléchargement et construction des images) |

Pour changer : `amlocal start --runtime docker`, `amlocal runtime docker` pendant que la plateforme tourne, ou la page **Paramètres**. Le choix s'applique aux nouveaux jobs et déploiements.

## 6. Comment les coûts sont simulés

Chaque ressource facturable ouvre un compteur à sa création et le ferme à sa suppression. Le coût vaut prix horaire × nombre d'instances × durée.

- **Espace de travail** : 0,007 $/h (stockage, registre, coffre de clés).
- **Nœud de cluster** : facturé seulement quand il est allumé. Avec `min_instances: 0`, le coût est nul au repos ; avec `min_instances: 1`, un nœud tourne en permanence.
- **Instance de calcul** : facturée tant qu'elle est démarrée (`amlocal ml compute stop`).
- **Déploiement** : facturé **chaque heure où il existe**, même sans aucune requête et même plateforme arrêtée.

Prix de catalogue, région westeurope, Linux :

- DS3_v2 0,272 $/h ;
- DS11_v2 0,19 $/h ;
- D2as_v4 0,115 $/h ;
- E4s_v3 0,32 $/h ;
- NC6s_v3 (GPU) 3,823 $/h.

Ces prix ont été relevés le 29/11/2026. Les autres tailles sont des ordres de grandeur. Le crédit de départ est de 100 $, comme celui d'un abonnement étudiant.

## 7. Réglages

Ce sont des variables d'environnement, à définir avant `amlocal start` (et `AMLOCAL_PORT` aussi avant chaque commande) :

| Variable | Rôle | Défaut |
|---|---|---|
| `AMLOCAL_HOME` | dossier des données de la plateforme | `~/.amlocal` |
| `AMLOCAL_PORT` | port du studio et de l'API | `8800` |
| `AMLOCAL_DELAI_NOEUD` | démarrage simulé d'un nœud (secondes) | `8` |
| `AMLOCAL_CREDIT` | crédit simulé de départ (USD) | `100` |
| `AMLOCAL_CA_BUNDLE` | certificat du proxy de l'établissement, pour que les builds Docker puissent télécharger les paquets | — |

Les serveurs MLflow des espaces de travail utilisent les ports à partir de 5100, et les instances de déploiement les ports à partir de 8900. Tout reste sur `127.0.0.1` : rien n'est exposé sur le réseau.

## 8. Dépannage

| Symptôme | Solution |
|---|---|
| `La plateforme ne répond pas sur http://127.0.0.1:8800` | Lancez `amlocal start` dans un autre terminal, avec le même environnement virtuel activé. |
| Port 8800 déjà pris | Définissez `AMLOCAL_PORT=8801` dans les deux terminaux. |
| Job `Failed` : « Paquets absents de votre environnement » | `pip install` des paquets cités, ou passez en exécution Docker. |
| Job `Failed` : une erreur Python | `amlocal ml job show -n NOM` ou l'onglet *Journaux* du job : c'est l'erreur de votre script. |
| Exécution Docker : « le service ne répond pas » | Démarrez Docker Desktop, puis relancez le job. |
| Build Docker bloqué derrière le proxy de l'école | Définissez `AMLOCAL_CA_BUNDLE=chemin/vers/certificat.crt` avant `amlocal start`. |
| Nom de point de terminaison « déjà pris » | Le nom doit être unique, comme dans une région du cloud : ajoutez vos initiales. |
| Tout recommencer de zéro | Arrêtez la plateforme, supprimez le dossier `~/.amlocal` (sous Windows : `%USERPROFILE%\.amlocal`), relancez. |

## 9. Limites (ce qui n'est pas simulé)

- Les jobs de type *pipeline*, *sweep* et *AutoML*, ainsi que les planifications (`schedule`).
- Les points de terminaison par lots.
- Les déploiements avec script de score (`code_configuration`) : seuls les modèles MLflow sont pris en charge (déploiement sans code), comme au TP 12.
- L'authentification Entra ID et les rôles (RBAC).
- Le réseau privé et les quotas réels. Ici, `max_instances` est limité à 8 et `instance_count` à 4.
- Les notebooks des instances de calcul.

## 10. Notes pour l'enseignant

- **Distribution** : donnez le dossier zippé **sans** `.venv`, `build` ni `amlocal.egg-info` (le `.venv` ne fonctionne que sur la machine où il a été créé). L'étudiant suit [INSTALLATION.md](INSTALLATION.md).
- **Installation en salle** : `1-installer.bat` (ou `bash installer.sh`) ; à la main, `pip install .` dans un environnement virtuel suffit. Les dépendances sont Flask, MLflow, scikit-learn, pandas, PyYAML, jmespath et requests. Faites lancer `amlocal diagnostic`, puis `exemple-tp12/parcours-complet.sh` (ou `.ps1`) pour valider chaque poste.
- **Ce que l'étudiant apprend ici comme dans le cloud** :
  - versions immuables des données et des environnements ;
  - un job = code + données + environnement + calcul ;
  - traçabilité job → run MLflow → version du modèle → déploiement ;
  - bascule de trafic sans redéploiement ;
  - coût à l'heure des ressources qui restent allumées.
- **Question 2 du TP 12** (`min_instances: 0`) : faites créer un second cluster avec `--min-instances 1`, puis observez la page *Coûts* et la projection mensuelle.
- **L'oubli** : arrêtez la plateforme sans supprimer le point de terminaison et relancez-la le lendemain. Le coût a continué de courir pendant la nuit.
- Le même code se transpose sur Azure ML : seul `az` remplace `amlocal`.
