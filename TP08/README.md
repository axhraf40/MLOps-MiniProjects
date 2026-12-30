# TP 8 : guide de lancement

Techniques XAI : SHAP, LIME, PDP, EBM, équité  
Date : 30 décembre 2026  
Dossier : C:\mlops\tp-mlops  

## Captures

Extraites du compte rendu, prises pendant l'exécution réelle du TP sur le poste.

![Beeswarm SHAP sur 400 transactions de test, classe fraude.](captures/01.png)

*Beeswarm SHAP sur 400 transactions de test, classe fraude.*

![Waterfall SHAP de Mme Benali : de la moyenne 0,115 à la prédiction 0,89.](captures/02.png)

*Waterfall SHAP de Mme Benali : de la moyenne 0,115 à la prédiction 0,89.*

![PDP (pointillés) et 60 courbes ICE pour le montant et l'ancienneté.](captures/03.png)

*PDP (pointillés) et 60 courbes ICE pour le montant et l'ancienneté.*

![Exécution refusée dans Prefect : expliquer en vert, controler en rouge.](captures/04.png)

*Exécution refusée dans Prefect : expliquer en vert, controler en rouge.*


## 1. Ce qui est déjà en place

- Dans C:\mlops\tp-mlops\.venv : SHAP 0.51.0, LIME 0.2.0.1, InterpretML 0.7.8, Fairlearn 0.15.0, H2O 3.46.0.12, Prefect 3.9.1.
- Modèle expliqué : models\model.pkl, la forêt du TP 3 (300 arbres, profondeur 12, F1 0.8636). Dossier fil rouge : Mme Benali, 1 800 MAD, de nuit, 30 mois d'ancienneté, 4 transactions en 24 h (data\benali.csv).
- Scripts dans src : xai_commun.py (chargement commun), xai_importance.py, xai_pdp.py, xai_local.py, xai_global.py, xai_lime.py, contrefactuel.py, fuite.py, lisibles.py, ebm_monotonie.py, equite.py, h2o_xai.py, flow_xai.py.
- Orange 3.40 avec l'add-on Explain 0.6.11 dans C:\mlops\orange-env ; workflow workflows\explication-tp8.ows.
- MODEL_CARD.md avec la rubrique « Limites connues » complétée.

Aucun serveur n'est nécessaire pour la partie A. Terminal de travail :

```powershell
cd C:\mlops\tp-mlops
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.venv\Scripts\Activate.ps1
$env:PYTHONIOENCODING = 'utf-8'
```

## 2. Partie A : expliquer la forêt (étapes 1 à 11)

```powershell
python src/xai_importance.py
python src/xai_pdp.py
python src/xai_local.py
python src/xai_global.py
python src/xai_lime.py
python src/contrefactuel.py
python src/fuite.py
python src/lisibles.py
python src/ebm_monotonie.py
python src/equite.py
```

| Script | Résultat attendu (30/12/2026) |
|---|---|
| xai_importance.py | P(fraude) Mme Benali 0.8899 ; permutation montant 0.591, freq_24h 0.265, anciennete 0.263, nuit 0.193 |
| xai_pdp.py | PDP montant de 0.004 à 0.447, anciennete de 0.033 à 0.239 ; reports\pdp_ice.png |
| xai_local.py | moyenne 0.1153 ; nuit +0.3677, montant +0.3555, anciennete +0.0798, freq_24h -0.0284 ; somme 0.8899 ; reports\shap_benali.png |
| xai_global.py | SHAP moyen : montant 0.1155, anciennete 0.0578, nuit 0.0572, freq_24h 0.0555 ; shap_global.png et shap_montant.png |
| xai_lime.py | 10 tirages (500 et 2000 voisins) : montant +0.38 à +0.50 et nuit +0.18 à +0.25 toujours positifs ; anciennete et freq_24h changent de signe |
| contrefactuel.py | réel 0.89 ; de jour 0.098 ; montant 530 MAD 0.415 ; ancienneté 92 mois 0.397 |
| fuite.py | F1 0.9323 avec statut_enquete (importance 0.754 contre 0.285 pour montant) ; écrit models\model_fuite.pkl et data\transactions_fuite.csv |
| lisibles.py | logistique 0.7407 puis 0.8593 avec log(montant) ; cote x0.928 par mois, x4.76 par transaction ; arbre prof. 3 : Mme Benali feuille 13, P 0.983 |
| ebm_monotonie.py | EBM F1 0.8538, P 0.984 ; boosting 0.8390 sans contrainte, 0.8527 avec ; substitut prof. 3 : 92.1 % d'accord, 56.9 % sur les fraudes ; reports\monotonie.png |
| equite.py | fausses alertes A 0.0108, B 0.0213 ; taux d'alerte A 0.0783, B 0.1506 |

Les images sont réécrites dans reports\ à chaque exécution, avec les mêmes valeurs.

## 3. Partie B : Orange (étape 12)

Dans un PowerShell sans venv activé ; le workflow s'exécute seul à l'ouverture.

```powershell
C:\mlops\orange-env\Scripts\python.exe -m Orange.canvas C:\mlops\tp-mlops\workflows\explication-tp8.ows
```

Double-cliquer sur Explain Prediction, Target class 1 : prédiction 0.91 (forêt Orange de 100 arbres, différente de celle de la partie A). Contributions : montant +0.38, nuit=0 +0.18, nuit=1 +0.17, anciennete +0.09, freq_24h -0.03. Feature Importance : montant 0.275, nuit 0.094, freq_24h 0.083, anciennete 0.058.

## 4. Partie B : H2O (étape 13)

Terminal séparé pour le serveur, avec Java 17 :

```powershell
$env:PATH = "C:\mlops\jdk\jdk-17.0.21+9\bin;" + $env:PATH
$JAR = (C:\mlops\tp-mlops\.venv\Scripts\python.exe -c "import h2o, os; print(os.path.dirname(h2o.__file__))") + "\backend\bin\h2o.jar"
java -jar $JAR -port 54321 -ip 127.0.0.1
```

Puis dans le terminal de travail (1 min, relance une recherche AutoML de 10 modèles) :

```powershell
python src/h2o_xai.py
```

Résultat attendu : « XGBoost is not available; skipping it », modèle expliqué GBM_1 ; importances montant 1.000, freq_24h 0.399, anciennete 0.340, nuit 0.279 ; contributions de Mme Benali en log-cote : BiasTerm -5.846, montant +4.407, nuit +3.648, anciennete +1.327, freq_24h -0.128 ; P(fraude) = 0.968 ; graphique reports\h2o_shap.png. Arrêter ensuite H2O par Ctrl+C.

## 5. Partie B : garde-fou Prefect (étape 14)

Serveur Prefect démarré comme au TP 7 (prefect server start, port 4200).

```powershell
python src/flow_xai.py
python src/flow_xai.py models/model_fuite.pkl data/transactions_fuite.csv
```

Premier appel : Completed, « importances : montant 0.586, freq_24h 0.283, anciennete 0.264, nuit 0.194 » et « explications plausibles : montant en tete (44%) ». Second appel : Failed, « variables non autorisees : ['statut_enquete'] ». Le même contrôle tourne dans python flow_mlops.py (TP 7), entre valider et notifier.

## 6. Tout arrêter

- Les scripts de la partie A s'arrêtent seuls.
- Orange : fermer la fenêtre sans enregistrer. H2O : Ctrl+C dans son terminal. Prefect : Ctrl+C.

## 7. Problèmes rencontrés sur ce poste

| Symptôme | Cause | Solution |
|---|---|---|
| h2o_xai.py : AttributeError sur None (version de la fiche) | get_best_model(algorithm='xgboost') renvoie None : pas de XGBoost sous Windows | repli sur le meilleur GBM (déjà dans le script) |
| H2O : « Only Java versions 8-17 are supported » | Java 21 par défaut | JDK 17 de C:\mlops\jdk en tête de PATH |
| flow_xai.py ne s'affiche pas dans l'interface Prefect | serveur Prefect arrêté : le flux tourne avec un serveur temporaire | démarrer prefect server start avant |
| UnicodeEncodeError dans un script Prefect | console en cp1252 | $env:PYTHONIOENCODING = 'utf-8' |
| Orange : contribution de nuit en deux lignes | Orange traite nuit comme catégorielle | additionner nuit=0 et nuit=1 |
| Valeurs SHAP un peu différentes de la fiche (0.0x) | SHAP 0.51.0 au lieu de 0.54.1, autre découpage pour Orange | le diagnostic (montant et nuit) est le même |

## Résultat de la vérification du 30/12/2026

Tous les scripts ont été relancés le 30 décembre 2026.
- Partie A (10 scripts) : toutes les valeurs sont identiques au compte rendu (0.8899, 0.1153 + contributions, tableau LIME des 10 tirages, contrefactuels, fuite 0.9323, logistique 0.8593, EBM 0.8538, monotonie 0.8390 / 0.8527, équité 0.0108 / 0.0213).
- Orange : workflow rejoué par script hors écran : prédiction 0.915, contributions montant +0.384, nuit=0 +0.184, nuit=1 +0.173, anciennete +0.092, freq_24h -0.026 ; importances identiques.
- H2O : GBM_1, P(fraude) 0.968, contributions identiques au compte rendu ; serveur arrêté ensuite.
- Prefect (serveur de test sur 4210) : flow_xai.py Completed (montant 44 %), puis Failed sur statut_enquete, comme attendu.
- Aucune modification de code pour ce TP.
