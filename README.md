# MLOps Mini-Projects : Déploiement d'applications intelligentes

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white) ![MLflow](https://img.shields.io/badge/MLflow-3.18-0194E2?logo=mlflow&logoColor=white) ![DVC](https://img.shields.io/badge/DVC-3.67-945DD6?logo=dvc&logoColor=white) ![Docker](https://img.shields.io/badge/Docker-29.4-2496ED?logo=docker&logoColor=white) ![Kubernetes](https://img.shields.io/badge/Kubernetes-kind-326CE5?logo=kubernetes&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white) ![Django](https://img.shields.io/badge/Django-6.1-092E20?logo=django&logoColor=white) ![Prefect](https://img.shields.io/badge/Prefect-3-024DFD?logo=prefect&logoColor=white) ![Windows](https://img.shields.io/badge/Windows-11-0078D6?logo=windows&logoColor=white)

<p align="center"><img src="media/apercu.gif" alt="Aperçu des 13 TP MLOps" width="100%"></p>

<p align="center"><a href="media/apercu.mp4">Version vidéo (MP4)</a></p>

Travaux pratiques du cours « Déploiement d'applications intelligentes » (MLOps), réalisés sous Windows 11.
Chaque TP a son dossier complet :

- `code/` : les programmes du TP (scripts Python, données, modèles, workflows, Dockerfile, manifestes Kubernetes, applications web et mobile) ;
- `generateurs/` : les scripts qui produisent le compte rendu et le guide ;
- `README.md` : guide de lancement (commandes PowerShell pas à pas, résultats attendus, problèmes connus) ;
- `TPxx-guide-de-lancement.docx` : le même guide au format Word ;
- `TPxx-compte-rendu.docx` : le compte rendu avec captures, table des matières et liste des figures.

| TP | Sujet | Code |
|----|-------|------|
| [TP01](TP01) | Découverte de la boîte à outils MLOps | [`TP01/code`](TP01/code) |
| [TP02](TP02) | Pipeline MLOps simple | [`TP02/code`](TP02/code) |
| [TP03](TP03) | Enregistrer modèles et artefacts avec MLflow | [`TP03/code`](TP03/code) |
| [TP04](TP04) | Versioning des données avec DVC | [`TP04/code`](TP04/code) |
| [TP04bis](TP04bis) | Prendre en main Git | [`TP04bis/code`](TP04bis/code) |
| [TP05](TP05) | AutoML et low-code (FLAML, Orange, KNIME) | [`TP05/code`](TP05/code) |
| [TP06](TP06) | Créer et déployer un modèle AutoML (H2O, FLAML) | [`TP06/code`](TP06/code) |
| [TP07](TP07) | Automatiser les workflows (Prefect, Node-RED) | [`TP07/code`](TP07/code) |
| [TP08](TP08) | Explicabilité (SHAP, LIME, PDP, EBM) | [`TP08/code`](TP08/code) |
| [TP09](TP09) | Conteneurs sur Kubernetes (Docker, kind) | [`TP09/code`](TP09/code) |
| [TP10](TP10) | Déployer et sécuriser une API REST | [`TP10/code`](TP10/code) |
| [TP11](TP11) | Applications web Flask, Django et mobile | [`TP11/code`](TP11/code) |
| [TP12](TP12) | Azure Machine Learning (plateforme locale amlocal) | [`TP12/code`](TP12/code) |

## Aperçu

<table>
<tr><td width="33%" valign="top"><a href="TP01"><img src="TP01/captures/01.png" alt="TP01"></a><br><b>TP01</b> : Découverte de la boîte à outils MLOps</td><td width="33%" valign="top"><a href="TP02"><img src="TP02/captures/01.png" alt="TP02"></a><br><b>TP02</b> : Pipeline MLOps simple</td><td width="33%" valign="top"><a href="TP03"><img src="TP03/captures/01.png" alt="TP03"></a><br><b>TP03</b> : Enregistrer modèles et artefacts avec MLflow</td></tr>
<tr><td width="33%" valign="top"><a href="TP04"><img src="TP04/captures/01.png" alt="TP04"></a><br><b>TP04</b> : Versioning des données avec DVC</td><td width="33%" valign="top"><a href="TP04bis"><img src="TP04bis/captures/01.png" alt="TP04bis"></a><br><b>TP04bis</b> : Prendre en main Git</td><td width="33%" valign="top"><a href="TP05"><img src="TP05/captures/01.png" alt="TP05"></a><br><b>TP05</b> : Explorer l'AutoML et le low-code</td></tr>
<tr><td width="33%" valign="top"><a href="TP06"><img src="TP06/captures/01.png" alt="TP06"></a><br><b>TP06</b> : Créer et déployer un modèle AutoML</td><td width="33%" valign="top"><a href="TP07"><img src="TP07/captures/01.png" alt="TP07"></a><br><b>TP07</b> : Automatiser les workflows MLOps</td><td width="33%" valign="top"><a href="TP08"><img src="TP08/captures/01.png" alt="TP08"></a><br><b>TP08</b> : Techniques d'explicabilité (XAI)</td></tr>
<tr><td width="33%" valign="top"><a href="TP09"><img src="TP09/captures/01.png" alt="TP09"></a><br><b>TP09</b> : Conteneurs sur Kubernetes</td><td width="33%" valign="top"><a href="TP10"><img src="TP10/captures/01.png" alt="TP10"></a><br><b>TP10</b> : Déployer et sécuriser une API REST</td><td width="33%" valign="top"><a href="TP11"><img src="TP11/captures/01.png" alt="TP11"></a><br><b>TP11</b> : Applications web Flask, Django et mobile</td></tr>
<tr><td width="33%" valign="top"><a href="TP12"><img src="TP12/captures/01.png" alt="TP12"></a><br><b>TP12</b> : Azure Machine Learning (plateforme locale amlocal)</td></tr>
</table>

## Organisation

- `TPxx/code/` est autonome : on le copie dans `C:\mlops\tp-mlops` (chemin sans espaces, celui des guides) et on y lance les commandes du guide. Les TP 1 à 8 partagent le même jeu de données `data/transactions.csv` (détection de fraude), recopié dans chaque dossier.
- `outils/` : scripts communs de capture et de mise en page (`rapport.py` pour les .docx en Times New Roman, captures Playwright et PowerShell).
- `bonus/` : TP de synthèse (médicaments CNOPS) et mini-projet MP17 (fraude carte).

## Installation rapide

```powershell
git clone https://github.com/axhraf40/MLOps-MiniProjects.git C:\mlops\depot
Copy-Item -Recurse C:\mlops\depot\TP02\code C:\mlops\tp-mlops      # exemple pour le TP 2
cd C:\mlops\tp-mlops
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Les autres dépendances (Docker Desktop, kind, Node.js, Java pour H2O et KNIME) sont indiquées dans le guide de chaque TP.

## Secrets

Aucun secret n'est versionné : les fichiers `.env`, les clés et certificats TLS du TP 10, la base SQLite et le mot de passe admin de Django sont exclus. Des modèles `*.env.example` donnent les noms des variables à remplir. La clé Django se lit dans la variable `DJANGO_SECRET_KEY`. Les certificats du TP 10 se régénèrent avec la commande du guide.

## Vérification du 30 décembre 2026

Chaque TP a été relancé sur le poste Windows 11 ; le détail est dans la section « Résultat de la vérification » de chaque `README.md`.

| TP | Résultat | Chiffre clé |
|----|----------|-------------|
| TP01 | OK | 5 entraînements, F1 de 0,6634 à 0,8669, modèle fraude-tp1 v1 en production |
| TP02 | OK | pipeline F1 0,8636 ; modèle refusé à max_depth 2 (F1 0,2013) |
| TP03 | OK | registre v1 à v3, service MLflow renvoie [1] et [0] |
| TP04 | OK | `dvc repro` reproduit les hachages de dvc.lock en 27 s ; cloner avec `core.autocrlf=false` |
| TP04bis | OK | 12 commits, tag v1, bundle valide |
| TP05 | OK | FLAML F1 0,8514 (10 s) ; KNIME en batch sans le composant AutoML (absent de la 5.8) |
| TP06 | OK | H2O StackedEnsemble AUC 0,987 ; FLAML servi en 10,7 ms |
| TP07 | OK | flux Prefect Completed (F1 0,8636 accepté) ; Node-RED journalise les pannes |
| TP08 | OK | SHAP, LIME, PDP, EBM, équité : mêmes valeurs que le compte rendu |
| TP09 | OK | Docker puis kind : 2 pods, 123 réponses sans erreur, rollout et retour arrière |
| TP10 | OK | pytest 5 passed ; les 5 attaques échouent contre la version sécurisée |
| TP11 | OK | API, Flask, Django et application mobile (web) donnent 0,8899 |
| TP12 | OK | parcours amlocal complet : job, registre, endpoint, bascule bleu/vert, coût 0 $/h à la fin |
