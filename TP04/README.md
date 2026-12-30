# TP 4 : guide de lancement

*Versionner données et expérimentations avec DVC*  
*Date : 30 décembre 2026*  
*Dossier : C:\mlops\tp-mlops, stockage DVC C:\dvcstore*  

## Captures

Extraites du compte rendu, prises pendant l'exécution réelle du TP sur le poste.

![Pointeur v1, tag v1, dvc push ; puis montants multipliés par 1,3, dvc status, tag v2, dvc push.](captures/01.png)

*Pointeur v1, tag v1, dvc push ; puis montants multipliés par 1,3, dvc status, tag v2, dvc push.*

![Premier dvc repro : les trois étapes tournent, dvc.lock est créé ; dvc dag dessine le graphe.](captures/02.png)

*Premier dvc repro : les trois étapes tournent, dvc.lock est créé ; dvc dag dessine le graphe.*

![Trois dvc exp run, le tableau dvc exp show et dvc metrics diff HEAD.](captures/03.png)

*Trois dvc exp run, le tableau dvc exp show et dvc metrics diff HEAD.*


## 1. Ce qui est déjà en place

- DVC 3.67.1 dans le venv du projet, initialisé depuis le TP 1.
- Stockage distant « local » : le dossier C:\dvcstore (fichier .dvc/config).
- data/transactions.csv suivi par DVC (pointeur data/transactions.csv.dvc), trois versions taguées dans Git : v1, v2 et v3.
- dvc.yaml : pipeline preparer, entrainer, evaluer ; dvc.lock : empreintes de la dernière exécution ; params.yaml : réglages (300 arbres, profondeur 12).
- La branche main est revenue aux données v1 (commit 9c508c4) pour les TP 5 à 7.

| Tag | Première ligne de données | MD5 du CSV |
|---|---|---|
| v1 (et main) | 493.42,4,3,0,0 | cf9f6f86c141e7df32c61715c493483f |
| v2 | 641.45,4,3,0,0 (montants × 1,3) | 21e203794a21e494f757ce4d886c6265 |
| v3 | 641.45,4,3,0,0 | 21e203794a21e494f757ce4d886c6265 |

**Ne pas changer de version des données dans C:\mlops\tp-mlops tant que les TP 5 à 8 tournent** : ils attendent v1. Les manipulations de versions (git checkout v1, dvc checkout) se font dans un clone, section 5.

## 2. Ouvrir le projet et contrôler l'état

```powershell
cd C:\mlops\tp-mlops
.\.venv\Scripts\Activate.ps1
dvc version                     # DVC version: 3.67.1
dvc remote list                 # local  C:\dvcstore
dvc status                      # Data and pipelines are up to date.
dvc dag                         # transactions.csv.dvc -> preparer -> entrainer -> evaluer
dvc metrics show                # f1 0.8636  precision 0.8769  recall 0.8507
```

## 3. Rejouer le pipeline (étapes 5 et 6)

```powershell
dvc repro
```

Sans changement, les trois étapes sont sautées (« didn't change, skipping »). Pour voir le déclenchement ciblé, lancer une expérimentation plutôt que de modifier params.yaml. Elle réécrit models/model.pkl : si les TP 5 à 8 sont en cours, la lancer dans le clone de la section 5.

```powershell
$env:PYTHONUTF8 = 1
dvc exp run -n essai-p6 -S entrainement.max_depth=6
# preparer sautee, entrainer et evaluer relancees
# evaluation : {'f1': 0.8306, 'precision': 0.9035, 'recall': 0.7687}
dvc exp show --no-pager
```

PYTHONUTF8=1 évite le plantage de dvc exp show (« 'charmap' codec can't encode characters ») dans la console Windows. Après l'essai, revenir à l'état commité :

```powershell
git checkout -- params.yaml dvc.lock reports
dvc checkout
dvc exp remove essai-p6
dvc status                      # Data and pipelines are up to date.
```

## 4. Expérimentations multiples (étape 7)

```powershell
dvc exp run -S entrainement.max_depth=8
dvc exp run -S entrainement.max_depth=16
dvc exp run -S entrainement.n_estimators=600 -S entrainement.max_depth=20
dvc exp show --no-pager
dvc metrics diff HEAD
```

Valeurs du compte rendu (données v2) : profondeur 8, F1 0,8594 ; profondeur 16, F1 0,8626 ; 600 arbres profondeur 20, F1 0,8593. Chaque essai prend 20 à 60 s. Remettre l'état commité comme à la section 3.

## 5. Retour arrière et travail en équipe dans un clone (étapes 4 et 8)

Le clone simule le collègue et laisse le projet intact. Option importante : core.autocrlf=false, sinon Git convertit les fichiers en \r\n, leurs empreintes changent et dvc status signale src/preparer.py comme modifié.

```powershell
$c = "$env:TEMP\collegue"
Remove-Item -Recurse -Force $c -ErrorAction SilentlyContinue
git -c core.autocrlf=false clone C:\mlops\tp-mlops $c
cd $c
git config core.autocrlf false
dvc pull data/transactions.csv.dvc
Get-FileHash -Algorithm MD5 data\transactions.csv     # CF9F6F86...
```

Voyage entre versions (Git restaure le pointeur, DVC le contenu) :

```powershell
git checkout v2
dvc pull data/transactions.csv.dvc
Get-Content data\transactions.csv -TotalCount 2       # 641.45,4,3,0,0
git checkout v1
dvc checkout data/transactions.csv.dvc
Get-Content data\transactions.csv -TotalCount 2       # 493.42,4,3,0,0
git checkout main
dvc checkout data/transactions.csv.dvc
```

Le stockage contient seulement les versions du CSV : data/prepare et models/model.pkl n'y ont pas été poussés. Dans le clone, dvc pull complet affiche donc « Checkout failed for data\prepare, models\model.pkl » ; dvc repro les recalcule en 27 s, avec exactement les empreintes de dvc.lock :

```powershell
dvc repro
# evaluation : {'f1': 0.8636, 'precision': 0.8769, 'recall': 0.8507}
dvc status                      # Data and pipelines are up to date.
```

## 6. Tout arrêter

DVC ne laisse aucun processus en arrière-plan. Supprimer le clone quand il ne sert plus :

```powershell
cd C:\mlops\tp-mlops
Remove-Item -Recurse -Force "$env:TEMP\collegue"
```

## 7. Problèmes connus sur ce poste

| Symptôme | Cause | Solution |
|---|---|---|
| dvc status signale src\*.py modifiés dans un clone | core.autocrlf=true convertit en \r\n | cloner avec -c core.autocrlf=false |
| Checkout failed for data\prepare, models\model.pkl | sorties du pipeline jamais poussées dans C:\dvcstore | dvc repro dans le clone (27 s) |
| 'charmap' codec can't encode characters | console Windows en cp1252 | $env:PYTHONUTF8 = 1 avant dvc exp show |
| dvc checkout : missing files pour v2 | version absente du cache local du clone | dvc pull data/transactions.csv.dvc |
| rm -f gros.csv échoue | -f ambigu sous PowerShell | Remove-Item -Force gros.csv |

## Résultat de la vérification du 30/12/2026

Vérification faite dans le clone C:\mlops\verif\run1-4 ; le projet C:\mlops\tp-mlops n'a été lu qu'en lecture (dvc status : « Data and pipelines are up to date »).

- Premier clone avec autocrlf=true : dvc status signale preparer.py, entrainer.py et evaluer.py modifiés. Avec autocrlf=false : seules les sorties manquent.
- dvc pull : le CSV arrive, data/prepare et models/model.pkl sont absents du stockage.
- dvc repro (27 s) : 3 750 / 1 250 lignes, F1 0,8636, précision 0,8769, rappel 0,8507 ; dvc.lock identique à celui du projet, aux fins de ligne près ; second dvc repro : tout est sauté.
- Versions : v1 et main donnent 493.42 (MD5 cf9f6f86...), v2 et v3 donnent 641.45 (MD5 21e20379...).
- dvc exp run profondeur 6 : preparer sautée, F1 0,8306.
- Aucune correction de code ; le guide documente les deux pièges (fins de ligne, sorties non poussées).
