# TP 1 : guide de lancement

*Boîte à outils MLOps : MLflow Tracking, registre, DVC, script PowerShell*  
*Date : 30 décembre 2026*  
*Dossier : C:\mlops\tp-mlops*  

## Captures

Extraites du compte rendu, prises pendant l'exécution réelle du TP sur le poste.

![Expérimentation tp1-decouverte dans l'interface : les 11 exécutions (1 + 5 de l'étape 4 + 5 du script de l'étape 8).](captures/01.png)

*Expérimentation tp1-decouverte dans l'interface : les 11 exécutions (1 + 5 de l'étape 4 + 5 du script de l'étape 8).*

![Comparaison des cinq exécutions de l'étape 4 (bouton Compare).](captures/02.png)

*Comparaison des cinq exécutions de l'étape 4 (bouton Compare).*

![Onglet Models : fraude-tp1, version 1, alias @production.](captures/03.png)

*Onglet Models : fraude-tp1, version 1, alias @production.*


## 1. Ce qui est déjà en place

- Python 3.11.16 dans l'environnement virtuel C:\mlops\tp-mlops\.venv, avec MLflow 3.18.0, DVC 3.67.1, scikit-learn 1.9.1, pandas 3.1.1 (fichier requirements.txt).
- donnees.py : génère data/transactions.csv (5 000 transactions, 568 fraudes, graine 7).
- src/train.py : forêt aléatoire journalisée par mlflow.sklearn.autolog(), plus la métrique f1_test.
- src/enregistrer_tp1.py : enregistre la meilleure exécution sous fraude-tp1 et lui donne l'alias production.
- src/recharger_tp1.py : recharge models:/fraude-tp1@production et prédit une transaction suspecte.
- run_tp1.ps1 (et sa copie run_tp1.sh) : rejoue la génération des données et les cinq entraînements.
- Base de suivi mlflow.db et dossier mlartifacts, partagés par les TP 1 à 8 : ne pas les supprimer.

Les scripts écrivent sur http://127.0.0.1:5000. Le port 5000 est libre sur ce poste. Utiliser 127.0.0.1 et non localhost : localhost passe d'abord par IPv6 et ajoute environ 2,7 s par connexion.

## 2. Ouvrir le projet

```powershell
cd C:\mlops\tp-mlops
.\.venv\Scripts\Activate.ps1
python --version                 # Python 3.11.16
mlflow --version                 # mlflow, version 3.18.0
```

L'activation est indispensable : run_tp1.ps1 appelle python, et sans venv Windows trouve le Python 3.13 du poste, sans MLflow.

## 3. Démarrer le serveur MLflow (étape 2)

Dans un premier terminal, qui reste occupé par le serveur :

```powershell
cd C:\mlops\tp-mlops
.\.venv\Scripts\Activate.ps1
mlflow server --host 127.0.0.1 --port 5000 `
  --backend-store-uri sqlite:///mlflow.db `
  --default-artifact-root ./mlartifacts
```

Le serveur est prêt après 10 à 20 s, quand la ligne « Application startup complete » apparaît. Vérification depuis un second terminal :

```powershell
Invoke-RestMethod http://127.0.0.1:5000/health          # OK
```

L'interface est sur http://127.0.0.1:5000. L'avertissement sur les « jobs » au démarrage est normal sous Windows.

## 4. Générer les données et entraîner (étapes 1, 3 et 4)

Dans le second terminal, venv activé :

```powershell
python donnees.py
# data/transactions.csv ecrit : 5000 lignes, 568 fraudes
Get-FileHash -Algorithm MD5 data\transactions.csv     # CF9F6F86C141E7DF32C61715C493483F
```

Le fichier régénéré est identique octet pour octet à la version suivie par DVC : relancer donnees.py ne modifie pas les données du projet.

```powershell
foreach ($p in '100 4', '200 8', '300 12', '500 16', '600 24') {
  $a = $p -split ' '; python src/train.py $a[0] $a[1]
}
```

Résultats attendus (vérifiés le 30 décembre 2026) :

| Exécution | F1 test | Durée mesurée |
|---|---|---|
| rf-100-4 | 0,6634 | 44 s |
| rf-200-8 | 0,8549 | 21 s |
| rf-300-12 | 0,8636 | 27 s |
| rf-500-16 | 0,8669 | 34 s |
| rf-600-24 | 0,8636 | 58 s |

Les cinq entraînements prennent 4 min 25 s au total sur ce poste chargé. Chaque exécution affiche un avertissement sur le format pickle : il vient d'autolog et n'empêche rien.

Dans l'interface : expérience tp1-decouverte, cocher les cinq exécutions, bouton Compare.

## 5. Registre et rechargement (étapes 5 et 6)

```powershell
python src/enregistrer_tp1.py
# meilleure execution : rf-500-16 ... F1 0.8669
# version 1 promue en production   (version N+1 si le modele existe deja)
python src/recharger_tp1.py
# prediction : [1]
```

Le modèle attend des nombres décimaux pour montant : la requête doit envoyer 8500.0. Avec 8500, MLflow refuse la conversion int64 vers float64 (« Incompatible input types for column montant »).

## 6. DVC (étape 7) et script complet (étape 8)

DVC est déjà initialisé et le CSV déjà suivi. Contrôle en lecture seule :

```powershell
Get-Content data\transactions.csv.dvc     # md5 cf9f6f86..., size 85902
dvc status                                # Data and pipelines are up to date.
```

Le script complet rejoue tout (serveur MLflow démarré, venv activé) :

```powershell
.\run_tp1.ps1
```

Il ajoute cinq exécutions à tp1-decouverte et retrouve les mêmes F1.

## 7. Tout arrêter

Ctrl+C dans le terminal du serveur MLflow, puis deactivate pour quitter le venv. Si le terminal a été fermé sans Ctrl+C :

```powershell
Get-NetTCPConnection -LocalPort 5000 -State Listen | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
```

## 8. Problèmes connus sur ce poste

| Symptôme | Cause | Solution |
|---|---|---|
| ModuleNotFoundError: No module named 'mlflow' | venv non activé, Python 3.13 du poste utilisé | .\.venv\Scripts\Activate.ps1 |
| ConnectionRefused sur 127.0.0.1:5000 | serveur MLflow non démarré | section 3, attendre « Application startup complete » |
| Incompatible input types for column montant | entier envoyé, signature en double | envoyer 8500.0 |
| Empreinte différente de la fiche (6203c871...) | fins de ligne \r\n de pandas sous Windows | normal : cf9f6f86... sur ce poste, mêmes F1 |
| Connexions lentes à l'interface | localhost résolu en IPv6 d'abord | utiliser http://127.0.0.1:5000 |

## Résultat de la vérification du 30/12/2026

Vérification faite sur un clone du dépôt (C:\mlops\verif\run1-4), avec un serveur MLflow et une base neufs sur le port 5101, pour ne pas toucher à la base du projet utilisée par les autres TP. Seule l'adresse du serveur a été changée dans les scripts du clone.

- donnees.py : 5 000 lignes, 568 fraudes, MD5 cf9f6f86c141e7df32c61715c493483f, identique au pointeur DVC.
- Cinq entraînements : F1 0,6634 ; 0,8549 ; 0,8636 ; 0,8669 ; 0,8636, les valeurs du compte rendu du 4 novembre.
- enregistrer_tp1.py : rf-500-16 (run f9587c12...) devient la version 1 de fraude-tp1, alias production.
- recharger_tp1.py : prédiction [1] ; avec 8500 entier, l'erreur de signature attendue apparaît.
- Aucune correction de code nécessaire.
