# TP 2 : guide de lancement

*Pipeline MLOps simple : valider, préparer, entraîner, évaluer, enregistrer*  
*Date : 30 décembre 2026*  
*Dossier : C:\mlops\tp-mlops*  

## Captures

Extraites du compte rendu, prises pendant l'exécution réelle du TP sur le poste.

![Pipeline accepté : F1 0,8636 >= 0,82, version 1 de fraude-tp2, code de sortie 0.](captures/01.png)

*Pipeline accepté : F1 0,8636 >= 0,82, version 1 de fraude-tp2, code de sortie 0.*

![Expérimentation tp2-pipeline : une exécution parente dépliée avec ses trois enfants ; la troisième ligne est le refus.](captures/02.png)

*Expérimentation tp2-pipeline : une exécution parente dépliée avec ses trois enfants ; la troisième ligne est le refus.*

![Matrice de confusion journalisée comme artefact de l'exécution parente : 114 fraudes détectées, 20 manquées, 16 fausses alertes.](captures/03.png)

*Matrice de confusion journalisée comme artefact de l'exécution parente : 114 fraudes détectées, 20 manquées, 16 fausses alertes.*


## 1. Ce qui est déjà en place

- params.yaml : test_size 0.25, random_state 42, 300 arbres, profondeur 12, seuil_f1 0.82, contraintes du défi 1 (2 Mo, 11 ms).
- src/valider.py, src/preparer.py, src/entrainer.py, src/evaluer.py : une étape par script.
- pipeline.py : exécution MLflow parente « pipeline » et une exécution enfant par étape, expérience tp2-pipeline ; enregistre fraude-tp2 si F1 >= 0.82.
- MLproject : point d'entrée main = python pipeline.py, pour mlflow run.
- Défis : pipeline_defi.py, src/entrainer_defi.py, src/mesurer.py, src/seuil_cout.py ; fichier corrompu data/transactions_corrompu.csv.

pipeline.py réécrit data/prepare, models/model.pkl et reports/metrics.json. Avec params.yaml inchangé, les fichiers produits ont les mêmes empreintes que dans dvc.lock : dvc status reste propre. Seul reports/confusion.png change d'octets (Git le voit modifié). Les défis, eux, remplacent le modèle : section 6 pour revenir à l'état d'origine.

## 2. Démarrer MLflow

Terminal 1 (il reste occupé) :

```powershell
cd C:\mlops\tp-mlops
.\.venv\Scripts\Activate.ps1
mlflow server --host 127.0.0.1 --port 5000 `
  --backend-store-uri sqlite:///mlflow.db --default-artifact-root ./mlartifacts
```

Terminal 2, pour toutes les commandes suivantes :

```powershell
cd C:\mlops\tp-mlops
.\.venv\Scripts\Activate.ps1
Invoke-RestMethod http://127.0.0.1:5000/health          # OK
```

## 3. Les étapes une à une, puis le pipeline (étapes 1 à 5)

```powershell
python src/valider.py          # validation OK : 5000 lignes, taux de fraude 11.4%
python src/preparer.py         # 3750 lignes train / 1250 lignes test
python src/entrainer.py        # modele ecrit dans models/model.pkl
python src/evaluer.py          # {'f1': 0.8636, 'precision': 0.8769, 'recall': 0.8507}
python pipeline.py
$LASTEXITCODE                  # 0
```

Fin attendue : « modele accepte (F1 0.8636 >= 0.82) et enregistre » et une nouvelle version de fraude-tp2. Durée mesurée : 2 min environ, dont 1 min 30 pour l'enregistrement du modèle au format skops ; les quatre étapes enfants prennent 2 à 8 s chacune.

## 4. Le garde-fou (étape 6)

```powershell
(Get-Content params.yaml) -replace 'max_depth: 12', 'max_depth: 2' | Set-Content params.yaml
python pipeline.py             # modele refuse : F1 0.2013 < seuil 0.82
$LASTEXITCODE                  # 1
(Get-Content params.yaml) -replace 'max_depth: 2', 'max_depth: 12' | Set-Content params.yaml
```

Dans l'interface, l'exécution parente est Failed avec le tag statut = refuse, ses quatre enfants sont Finished et aucun modèle n'est enregistré. Précision 1,0 et rappel 0,1119 : le modèle ne signale que les cas évidents.

## 5. mlflow run (étape 7)

```powershell
$env:MLFLOW_TRACKING_URI = 'http://127.0.0.1:5000'
mlflow run . --env-manager local --experiment-name tp2-pipeline
```

Résultat : une exécution parente créée par mlflow run, F1 0,8636, une version de plus pour fraude-tp2, « succeeded ». Durée mesurée : 3 min.

## 6. Les défis

```powershell
python src/seuil_cout.py
# seuil 0.50 : 20800 MAD (20 fraudes manquees, 16 fausses alertes)
# meilleur seuil 0.06 : cout 7600 MAD, 2 fraudes manquees, 112 fausses alertes
python src/valider.py data/transactions_corrompu.csv
# 25 valeurs manquantes, 40 montants <= 0, nuit hors {0, 1} ; code de sortie 1
python pipeline_defi.py binome-ref
# F1 0.8636 | 8.15 Mo | 35 a 52 ms | contraintes NON respectees
```

Régression logistique du défi 1 : ajouter la ligne « algo: logreg » sous entrainement dans params.yaml, puis :

```powershell
python pipeline_defi.py binome-logreg preparer,entrainer_defi,evaluer,mesurer
# F1 0.8593 | 0.0 Mo | 3.1 ms | contraintes OK
```

**Revenir à l'état d'origine après les défis**, sans quoi les TP suivants trouvent le modèle du défi dans models/model.pkl :

```powershell
git checkout -- params.yaml reports
dvc checkout --force models/model.pkl
dvc status                     # Data and pipelines are up to date.
# si reports\metrics.json reste signale : dvc repro (10 a 30 s), qui retrouve les empreintes de dvc.lock
```

## 7. Tout arrêter

Ctrl+C dans le terminal 1. Si le serveur tourne encore sans terminal :

```powershell
Get-NetTCPConnection -LocalPort 5000 -State Listen | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
Remove-Item Env:MLFLOW_TRACKING_URI
```

## 8. Problèmes connus sur ce poste

| Symptôme | Cause | Solution |
|---|---|---|
| No module named 'yaml' dans une étape | sous-processus « python » hors venv | déjà corrigé : pipeline.py appelle sys.executable |
| mlflow run échoue sur conda | environnement conda par défaut | --env-manager local |
| mlflow run écrit dans ./mlruns | MLFLOW_TRACKING_URI non défini | $env:MLFLOW_TRACKING_URI = 'http://127.0.0.1:5000' |
| Latence du défi 1 variable (34 à 52 ms) | poste chargé par d'autres applications | comparer les modèles dans la même session |
| Pipeline lent (2 à 3 min) | sérialisation skops d'une forêt de 22 Mo | normal ; les étapes elles-mêmes durent moins de 30 s |

## Résultat de la vérification du 30/12/2026

Vérification faite sur le clone C:\mlops\verif\run1-4 avec un serveur MLflow neuf sur le port 5101 (adresse changée dans les scripts du clone seulement).

- valider.py : 5 000 lignes, 11,4 % de fraude ; sur le fichier corrompu : trois erreurs et code 1.
- pipeline.py : F1 0,8636, précision 0,8769, rappel 0,8507 ; fraude-tp2 version 1 ; parente 116 s, enfants 2,4 / 6,7 / 5,6 / 7,5 s.
- max_depth 2 : F1 0,2013, parente Failed, tag statut = refuse, code de sortie 1.
- mlflow run : fraude-tp2 version 2, 183 s.
- Défi 2 : seuil 0,06, 7 600 MAD au lieu de 20 800 MAD. Défi 1 : forêt 8,15 Mo et 52,3 ms (hors contraintes), régression logistique F1 0,8593 en 3,1 ms (contraintes respectées).
- Aucune correction de code nécessaire.
