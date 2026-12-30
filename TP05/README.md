# TP 5 : guide de lancement

AutoML et low-code : FLAML, Orange, KNIME  
Date : 30 décembre 2026  
Dossier : C:\mlops\tp-mlops  

## Captures

Extraites du compte rendu, prises pendant l'exécution réelle du TP sur le poste.

![Le workflow fraude-tp5.ows ouvert dans le canevas d'Orange 3.40.](captures/01.png)

*Le workflow fraude-tp5.ows ouvert dans le canevas d'Orange 3.40.*

![Trois budgets : 10 s (lgbm, F1 0,8514), 60 s (xgboost, F1 0,8359), 120 s (lgbm, F1 0,8636).](captures/02.png)

*Trois budgets : 10 s (lgbm, F1 0,8514), 60 s (xgboost, F1 0,8359), 120 s (lgbm, F1 0,8636).*

![Matrice de confusion du Gradient Boosting : 113 fraudes détectées sur 142, 29 manquées, 15 fausses alertes.](captures/03.png)

*Matrice de confusion du Gradient Boosting : 113 fraudes détectées sur 142, 29 manquées, 15 fausses alertes.*

![Les 15 nœuds du workflow et son exécution en mode batch : « Workflow executed sucessfully ».](captures/04.png)

*Les 15 nœuds du workflow et son exécution en mode batch : « Workflow executed sucessfully ».*


## 1. Ce qui est déjà en place

- Environnement Python du projet : C:\mlops\tp-mlops\.venv (Python 3.11.16, FLAML 2.7.0, MLflow 3.18.0, scikit-learn 1.9.1).
- Données en version v1 : la première ligne de data\transactions.csv commence par 493.42. Ne pas faire de dvc checkout pendant le TP.
- Scripts : src\reference.py, src\automl.py (budget en secondes), src\inspecter_automl.py (journal reports\flaml.log).
- Orange 3.40.0 dans son propre environnement C:\mlops\orange-env, workflow workflows\fraude-tp5.ows et modèle models\fraude-gb.pkcls.
- KNIME 5.8.3 LTS portable dans C:\mlops\knime58 (le mode batch a disparu après la 5.8). Workflow workflows\tp5-fraude, archive workflows\tp5-fraude.knwf.
- Copie du workflow KNIME sans le composant AutoML : C:\mlops\knime-workflows\tp5-sans-automl (voir section 5).
- Script de lancement batch : C:\mlops\tools\knime_run.ps1 (paramètre -wf pour choisir le workflow).

## 2. Ouvrir le terminal de travail et démarrer MLflow

Terminal 1, à laisser ouvert (interface sur http://127.0.0.1:5000) :

```powershell
cd C:\mlops\tp-mlops
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.venv\Scripts\Activate.ps1
mlflow server --host 127.0.0.1 --port 5000 --backend-store-uri sqlite:///mlflow.db --default-artifact-root ./mlartifacts
```

Terminal 2 : le terminal de travail, pour toutes les commandes suivantes.

```powershell
cd C:\mlops\tp-mlops
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.venv\Scripts\Activate.ps1
$env:PYTHONIOENCODING = 'utf-8'
```

Les scripts lisent MLFLOW_TRACKING_URI s'il est défini, sinon ils utilisent http://127.0.0.1:5000. Si le port 5000 est pris, lancer le serveur sur un autre port (par exemple 5102) et faire $env:MLFLOW_TRACKING_URI = 'http://127.0.0.1:5102'.

## 3. Référence et FLAML (étapes 1 à 3)

```powershell
python src/reference.py
python src/automl.py 10
python src/automl.py 60
python src/automl.py 120
python src/inspecter_automl.py
```

| Commande | Résultat du 30/12/2026 | Durée |
|---|---|---|
| reference.py | F1 = 0.7407 | 2 s |
| automl.py 10 | lgbm, F1 0.8514 | 25 s |
| automl.py 60 | xgboost, F1 0.8359 | 75 s |
| automl.py 120 | xgboost, F1 0.8359 (0.8636 le 4 novembre) | 135 s |
| inspecter_automl.py | 7 familles : lgbm, rf, xgboost, extra_tree, xgb_limitdepth, sgd, lrl1 ; meilleur essai 0.86 s ; flaml.log de 9 lignes | 65 s |

Avec un budget en secondes, le nombre d'essais dépend de la charge du poste : le F1 à 60 et 120 s peut varier d'une exécution à l'autre. C'est attendu et c'est la raison du budget en essais du TP 6.

Dans MLflow : expérience tp5-automl, une exécution par budget (paramètres outil, budget_s, modele_retenu ; métriques f1, duree_s).

## 4. Orange (étapes 4 à 6)

Dans un PowerShell sans venv activé. La fenêtre met 20 à 40 s à s'ouvrir, le workflow s'exécute seul.

```powershell
C:\mlops\orange-env\Scripts\python.exe -m Orange.canvas C:\mlops\tp-mlops\workflows\fraude-tp5.ows
```

Double-cliquer sur Test and Score (Test on test data, classe cible 1), puis sur Confusion Matrix (Gradient Boosting).

| Modèle | AUC | CA | F1 | Précision | Rappel |
|---|---|---|---|---|---|
| Logistic Regression | 0.979 | 0.952 | 0.781 | 0.811 | 0.754 |
| kNN (normalisé) | 0.964 | 0.951 | 0.780 | 0.800 | 0.761 |
| Tree | 0.845 | 0.950 | 0.756 | 0.857 | 0.676 |
| Random Forest (100 arbres) | 0.984 | 0.963 | 0.833 | 0.858 | 0.810 |
| Gradient Boosting | 0.989 | 0.965 | 0.837 | 0.883 | 0.796 |

Avant normalisation, le kNN donne F1 0.478 et la forêt à 10 arbres 0.813. Matrice du Gradient Boosting : [[1093, 15], [29, 113]], soit 29 fraudes manquées et 15 fausses alertes. Le modèle fraude-gb.pkcls pèse 321 858 octets.

## 5. KNIME (étapes 7 à 10)

Exécution en mode batch, sans interface, environ 50 s. Utiliser la copie sans composant AutoML :

```powershell
powershell -ExecutionPolicy Bypass -File C:\mlops\tools\knime_run.ps1 -wf C:\mlops\knime-workflows\tp5-sans-automl
```

Résultat attendu : « Workflow executed sucessfully » et trois fichiers réécrits dans reports\knime (logreg.xlsx, random_forest.xlsx, gbt.xlsx). Pour lire les F1 :

```powershell
python -W ignore -c "import pandas as pd; [print(f, pd.read_excel(f'reports/knime/{f}.xlsx', sheet_name='statistiques').iloc[1]['F-measure']) for f in ['logreg','random_forest','gbt']]"
```

| Modèle KNIME | F1 classe 1 | Précision | Rappel | Matrice [[VN, FP], [FN, VP]] |
|---|---|---|---|---|
| Logistic Regression | 0.7619 | 0.8727 | 0.6761 | [[1094, 14], [46, 96]] |
| Random Forest (100 modèles) | 0.8699 | 0.9213 | 0.8239 | [[1098, 10], [25, 117]] |
| Gradient Boosted Trees | 0.8441 | 0.9174 | 0.7817 | [[1098, 10], [31, 111]] |

**Pourquoi pas le workflow complet.** Lancé sans -wf, knime_run.ps1 exécute workflows\tp5-fraude, qui contient le composant AutoML (nœud 13). Ce composant, enregistré avec KNIME 5.12, utilise un nœud Table Creator absent de la 5.8 : il échoue (« Node can't be executed »), le batch se termine par « Workflow did not execute sucessfully » et la branche Gradient Boosted Trees (Scorer 12, Excel Writer 17) n'est pas exécutée. L'étape 10 reste non réalisée.

Interface graphique (facultatif, import non testé) :

```powershell
C:\mlops\knime58\knime_5.8.3\knime.exe -data C:\mlops\knime-workspace58
```

Puis Menu, Import workflow, choisir C:\mlops\tp-mlops\workflows\tp5-fraude.knwf, et Shift+F7 pour tout exécuter.

## 6. Tout arrêter

- Orange et KNIME : fermer la fenêtre (Ne pas enregistrer les modifications si le canevas le demande).
- MLflow : Ctrl+C dans le terminal 1.
- Le mode batch de KNIME s'arrête seul ; s'il dépasse 25 min, knime_run.ps1 tue le processus.

## 7. Problèmes rencontrés sur ce poste

| Symptôme | Cause | Solution |
|---|---|---|
| Connection refused vers le port 5000 | serveur MLflow arrêté | démarrer le terminal 1, ou définir MLFLOW_TRACKING_URI vers le bon port |
| F1 FLAML différent à 60 ou 120 s | budget en secondes, dépend de la charge | normal ; comparer avec le budget en essais du TP 6 |
| « Workflow did not execute sucessfully » dans KNIME | composant AutoML incompatible avec KNIME 5.8 | lancer la copie tp5-sans-automl (section 5) |
| gbt.xlsx pas mis à jour | même cause : la branche GBT n'est pas exécutée quand le composant échoue | idem |
| Orange ne s'ouvre pas depuis le venv du projet | Orange vit dans C:\mlops\orange-env | utiliser C:\mlops\orange-env\Scripts\python.exe |
| Le cadre Info du widget File affiche « no target variable » | il décrit le fichier lu | la colonne Role fait foi : fraude est bien la cible |

## Résultat de la vérification du 30/12/2026

Tout a été relancé sur ce poste le 30 décembre 2026, serveur MLflow sur le port 5102 (MLFLOW_TRACKING_URI).
- reference.py : F1 0.7407, identique au compte rendu.
- automl.py 10 / 60 / 120 : 0.8514 (lgbm) / 0.8359 (xgboost) / 0.8359 (xgboost). Le 120 s diffère du compte rendu (0.8636) : budget en secondes, comportement attendu.
- inspecter_automl.py : 7 familles, flaml.log de 9 lignes, identique.
- Orange : le workflow rejoué par script (widgets réels, hors écran) donne exactement le tableau du compte rendu, matrice GB [[1093, 15], [29, 113]].
- KNIME batch : le workflow complet échoue sur le composant AutoML et ne produit plus gbt.xlsx. Correction : copie sans composant (C:\mlops\knime-workflows\tp5-sans-automl) et paramètre -wf ajouté à knime_run.ps1. Résultat : F1 0.7619 / 0.8699 / 0.8441, identiques au compte rendu.
- Modification de code : src/automl.py lit MLFLOW_TRACKING_URI (5000 par défaut).
- Non réalisé : composant AutoML de KNIME (étape 10), comme dans le compte rendu.
