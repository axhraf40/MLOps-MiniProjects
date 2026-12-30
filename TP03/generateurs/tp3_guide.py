import sys; sys.path.insert(0, r'C:\mlops\tools'); sys.path.insert(0, r'C:\mlops\rapports')
from rapport import construire
from guide_md import markdown
OUT = r'C:\Users\achra\Music\DEPLOIMENT D APP INTELLIGENTES\TP03-guide-de-lancement.docx'
MD = r'C:\mlops\verif\repo\TP03\README.md'

blocs = [
('titre', ['TP 3 : guide de lancement',
           'Modèles, artefacts, registre et service HTTP avec MLflow',
           'Date : 30 décembre 2026',
           'Dossier : C:\\mlops\\tp-mlops']),

('h1', '1. Ce qui est déjà en place'),
('liste', ["src/train_complet.py : journalise paramètres, quatre métriques (f1, precision, recall, roc_auc), trois tags (auteur, commit, jeu de données), deux artefacts (confusion.png, importances.json) et le modèle avec sa signature, expérience tp3-registre.",
           "src/registre_tp3.py : enregistre les trois meilleures exécutions sous le nom fraude.",
           "src/alias_tp3.py : alias staging sur la version 2, production sur la version 1, description de la version 1.",
           "src/retour_arriere_tp3.py : promeut la version 2, recharge models:/fraude@production, puis revient à la version 1.",
           "Le modèle fraude existe déjà dans mlflow.db : relancer registre_tp3.py ajoute les versions suivantes (4, 5, 6) au lieu de 1, 2, 3."]),
('p', "**Attention : les TP 5 à 8 lisent aussi le registre.** alias_tp3.py et retour_arriere_tp3.py déplacent l'alias production de fraude. Les lancer seulement si aucun autre TP n'est en cours, ou sur une base de test (section 7)."),
('p', "Port du service : 5111. Le port 8000 de la fiche est pris par Airbyte."),

('h1', '2. Démarrer MLflow'),
('code', "# terminal 1\ncd C:\\mlops\\tp-mlops\n.\\.venv\\Scripts\\Activate.ps1\nmlflow server --host 127.0.0.1 --port 5000 `\n  --backend-store-uri sqlite:///mlflow.db --default-artifact-root ./mlartifacts"),
('code', "# terminal 2\ncd C:\\mlops\\tp-mlops\n.\\.venv\\Scripts\\Activate.ps1\nInvoke-RestMethod http://127.0.0.1:5000/health          # OK"),

('h1', '3. Exécutions complètes (étape 1)'),
('p', "La boucle bash de la fiche (for p in ...; do ... done) ne marche pas sous PowerShell. Version PowerShell :"),
('code', "foreach ($p in '200 8', '300 12', '500 16') {\n  $a = $p -split ' '; python src/train_complet.py $a[0] $a[1]\n}\n# F1 = 0.8549   F1 = 0.8636   F1 = 0.8669"),
('p', "Durée mesurée : 70 à 160 s par exécution, surtout pour écrire model.skops (21,7 Mo). Dans l'interface (http://127.0.0.1:5000), expérience tp3-registre : onglet Artifacts pour confusion.png et importances.json ; le modèle est un « Logged Model » relié à l'exécution."),

('h1', '4. Le dossier du modèle (étape 2)'),
('code', "$m = Get-ChildItem mlartifacts -Recurse -Filter model.skops | Sort-Object LastWriteTime | Select-Object -Last 1\nGet-ChildItem $m.DirectoryName\nGet-Content (Join-Path $m.DirectoryName MLmodel) | Select-String 'serialization|sklearn_version|inputs|outputs'"),
('p', "Sept fichiers : MLmodel, model.skops, conda.yaml, python_env.yaml, requirements.txt, input_example.json, serving_input_example.json. Signature : quatre entrées double, une sortie long ; format skops, scikit-learn 1.9.1."),

('h1', '5. Registre, alias, retour arrière (étapes 3 à 5)'),
('code', "python src/registre_tp3.py\n# version 1 - F1 0.8669 / version 2 - F1 0.8636 / version 3 - F1 0.8549  (sur une base neuve)\npython src/alias_tp3.py\n# staging -> version 2 / production -> version 1\npython src/retour_arriere_tp3.py\n# production = version 2 | servi : [1]\n# production = version 1 | servi : [1]"),
('p', "Sur la base du projet, les numéros sont décalés de 3 à chaque relance de registre_tp3.py, alors que alias_tp3.py vise les versions 1 et 2 : il pose donc les alias sur les anciennes versions, ce qui reste cohérent avec le compte rendu."),

('h1', '6. Service HTTP (étapes 6 et 7)'),
('code', "# terminal 3, venv active (sinon Windows lance l'uvicorn de Python 3.13, sans MLflow)\ncd C:\\mlops\\tp-mlops\n.\\.venv\\Scripts\\Activate.ps1\n$env:MLFLOW_TRACKING_URI = 'http://127.0.0.1:5000'\nmlflow models serve -m models:/fraude@production --host 127.0.0.1 -p 5111 --env-manager local"),
('p', "Prêt en 15 à 20 s (« Uvicorn running on http://127.0.0.1:5111 »). Requêtes depuis le terminal 2 :"),
('code', "$u = 'http://127.0.0.1:5111/invocations'\n$ok = '{\"dataframe_records\": [{\"montant\": 8500.0, \"anciennete\": 3, \"freq_24h\": 9, \"nuit\": 1}]}'\nInvoke-RestMethod -Method Post -Uri $u -ContentType 'application/json' -Body $ok     # predictions : 1\ncurl.exe -s -X POST $u -H \"Content-Type: application/json\" -d '{\\\"dataframe_records\\\": [{\\\"montant\\\": 120.5, \\\"anciennete\\\": 80, \\\"freq_24h\\\": 2, \\\"nuit\\\": 0}]}'\n# {\"predictions\": [0]}\n$bad = '{\"dataframe_records\": [{\"montant\": 8500.0, \"anciennete\": 3, \"freq_24h\": 9}]}'\ntry { Invoke-RestMethod -Method Post -Uri $u -ContentType 'application/json' -Body $bad } catch { $_.Exception.Response.StatusCode.value__ }\n# 400 : Model is missing inputs ['nuit']"),
('p', "Sous PowerShell, curl est un alias d'Invoke-WebRequest : écrire curl.exe et échapper les guillemets du JSON."),

('h1', '7. Rejouer sans toucher à la base du projet'),
('p', "Pour tester sans déplacer les alias utilisés par les autres TP : copier le projet, démarrer un serveur neuf sur un autre port et faire pointer les scripts de la copie sur ce port."),
('code', "git -c core.autocrlf=false clone C:\\mlops\\tp-mlops C:\\mlops\\verif\\run1-4\ncd C:\\mlops\\verif\\run1-4\ndvc pull data/transactions.csv.dvc\nGet-ChildItem src\\*.py, pipeline*.py | ForEach-Object { (Get-Content $_) -replace '127.0.0.1:5000', '127.0.0.1:5101' | Set-Content $_ }\nmlflow server --host 127.0.0.1 --port 5101 --backend-store-uri sqlite:///mlflow.db --default-artifact-root ./mlartifacts"),

('h1', '8. Tout arrêter'),
('p', "Ctrl+C dans le terminal du service, puis dans celui du serveur MLflow. Si un port reste occupé :"),
('code', "foreach ($port in 5111, 5000) {\n  Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue |\n    ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }\n}"),
('p', "mlflow models serve lance un processus uvicorn enfant : arrêter seulement le parent laisse le port 5111 ouvert, d'où la boucle sur les ports."),

('h1', '9. Problèmes connus sur ce poste'),
('table', [['Symptôme', 'Cause', 'Solution'],
           ['Missing opening \'(\' after keyword \'for\'', 'boucle bash dans PowerShell', 'boucle foreach (section 3)'],
           ['mlflow models serve : No module named mlflow', 'venv non activé, uvicorn de Python 3.13', '.\\.venv\\Scripts\\Activate.ps1'],
           ['Port 8000 already in use', 'Airbyte', 'port 5111'],
           ['Le modèle n\'apparaît pas dans Artifacts', 'MLflow 3 : « Logged Model » séparé', 'onglet Models ou dossier mlartifacts\\<id>\\models\\m-...'],
           ['HTTP 400 sur une requête', 'colonne absente ou mal nommée', 'quatre colonnes : montant, anciennete, freq_24h, nuit'],
           ['Port 5111 encore occupé après arrêt', 'uvicorn enfant resté vivant', 'boucle de la section 8']]),
]

verification = [
('p', "Vérification faite sur le clone C:\\mlops\\verif\\run1-4, serveur MLflow neuf sur le port 5101, service sur le port 5111. La base mlflow.db du projet n'a pas été modifiée."),
('liste', ["train_complet.py : F1 0,8549 (144 s), 0,8636 (69 s), 0,8669 (156 s).",
           "Dossier du modèle : sept fichiers, model.skops 21 687 Ko, signature quatre double en entrée, long en sortie, scikit-learn 1.9.1.",
           "registre_tp3.py : versions 1, 2, 3 de F1 0,8669 ; 0,8636 ; 0,8549. alias_tp3.py : staging v2, production v1. retour_arriere_tp3.py : prédiction [1] avec v2 puis avec v1.",
           "Service : prédiction [1] pour la transaction suspecte, [0] pour la transaction ordinaire (Invoke-RestMethod et curl.exe), HTTP 400 « Model is missing inputs ['nuit'] » sans la colonne nuit. Le code d'erreur affiché est maintenant INVALID_PARAMETER_VALUE.",
           "Arrêt : le processus parent tué, l'uvicorn enfant gardait le port 5111 ; arrêté par son numéro de port.",
           "Aucune correction de code nécessaire."]),
]

if __name__ == '__main__':
    construire(blocs, OUT)
    markdown(blocs, MD, verification)
