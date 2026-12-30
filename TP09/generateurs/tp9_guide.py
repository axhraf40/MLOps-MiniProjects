import sys; sys.path.insert(0, r'C:\mlops\tools')
from rapport import construire
OUT = r'C:\Users\achra\Music\DEPLOIMENT D APP INTELLIGENTES\TP09-guide-de-lancement.docx'

blocs = [
('titre', ['TP 9 : guide de lancement',
           'Docker et Kubernetes (kind) sur ce poste',
           'Date : 3 décembre 2026',
           'Dossier : C:\\mlops\\tp-mlops\\fraude-api']),

('h1', '1. Ce qui est déjà en place'),
('liste', ["Docker Desktop 4.69.0 (moteur 29.4.0), kubectl 1.34.1 fourni par Docker Desktop.",
           "kind 0.33.0, installé avec winget : rouvrir PowerShell après l'installation pour qu'il soit dans le PATH.",
           "Le dossier C:\\mlops\\tp-mlops\\fraude-api : api/main.py, api/client.py, models/model.pkl, requirements.txt, Dockerfile, .dockerignore, k8s/.",
           "L'image fraude-api:1.0, normalement déjà construite. Si docker images fraude-api ne la montre plus (images Docker effacées), la reconstruire avec docker build -t fraude-api:1.0 . (section 3) : environ 5 min le 30/12/2026.",
           "L'image de nœud kindest/node:v1.32.2. Si elle a été effacée, kind create cluster la télécharge tout seul (environ 400 Mo)."]),
('p', "Ports utilisés ici : 8010 pour le conteneur et 8090 pour le tunnel Kubernetes. Les ports 8000, 8001 et 8080 de la fiche sont pris par Airbyte et Airflow."),

('h1', '2. Démarrer Docker Desktop'),
('code', "explorer.exe \"C:\\Program Files\\Docker\\Docker\\Docker Desktop.exe\"\ndocker version --format '{{.Server.Version}}'      # doit afficher 29.4.0"),
('p', "Laisser Docker Desktop ouvert pendant tout le TP : le fermer arrête le moteur, les conteneurs et le cluster. Le moteur répond en 10 à 60 s."),
('p', "**Si Docker s'arrête au démarrage avec « removing stale socket ... cannot be accessed by the system »**, renommer les deux dossiers de sockets puis relancer :"),
('code', "Get-Process \"Docker Desktop\",com.docker.backend -ErrorAction SilentlyContinue | Stop-Process -Force\n$s = Get-Random\nRename-Item \"$env:LOCALAPPDATA\\docker-secrets-engine\" \"docker-secrets-engine.old.$s\"\nRename-Item \"$env:LOCALAPPDATA\\Docker\\run\" \"run.old.$s\"\nRemove-Item \"$env:LOCALAPPDATA\\Docker\\backend.error.json\" -ErrorAction SilentlyContinue\nexplorer.exe \"C:\\Program Files\\Docker\\Docker\\Docker Desktop.exe\""),

('h1', '3. Partie A : lancer le service dans Docker'),
('code', "cd C:\\mlops\\tp-mlops\\fraude-api\ndocker images fraude-api                       # fraude-api:1.0 doit etre la\ndocker run -d --name fraude -p 8010:8000 fraude-api:1.0"),
('p', "Attendre 3 à 5 s (chargement du modèle), puis tester :"),
('code', "Invoke-RestMethod http://localhost:8010/health\n$corps = '{\"montant\": 1800, \"anciennete\": 30, \"freq_24h\": 4, \"nuit\": 1}'\nInvoke-RestMethod -Method Post -Uri http://localhost:8010/predict -ContentType \"application/json\" -Body $corps"),
('p', "Résultat attendu : statut ok, puis fraude True et probabilite 0.8899. La page interactive est sur http://localhost:8010/docs (POST /predict, Try it out, Execute)."),
('p', "Arrêter et supprimer le conteneur :"),
('code', "docker stop fraude\ndocker rm fraude"),
('p', "**Reconstruire l'image après une modification du code** (5 s grâce au cache ; 25 min si requirements.txt change, à cause du téléchargement) :"),
('code', "docker build -t fraude-api:1.0 ."),

('h1', '4. Partie B : déployer dans Kubernetes'),
('code', "kind create cluster --name tp-mlops --image kindest/node:v1.32.2\nkubectl get nodes                               # attendre STATUS Ready\nkind load docker-image fraude-api:1.0 --name tp-mlops\nkubectl apply -f k8s/\nkubectl get pods -w                             # Ctrl+C quand les 2 pods sont en 1/1"),
('p', "Appeler le service : ouvrir un second terminal pour le tunnel, qui occupe la fenêtre."),
('code', "# terminal 1\nkubectl port-forward service/fraude-api 8090:80\n# terminal 2\nInvoke-RestMethod http://localhost:8090/health\nInvoke-RestMethod -Method Post -Uri http://localhost:8090/predict -ContentType \"application/json\" -Body $corps"),
('p', "Le champ hote contient alors le nom d'un pod. Client de test dans le cluster, montée en charge et auto-réparation :"),
('code', "kubectl run client --rm -i --restart=Never --image=fraude-api:1.0 -- python api/client.py 10\nkubectl scale deployment fraude-api --replicas=4\nkubectl delete pod NOM_D_UN_POD\nkubectl get pods\nkubectl scale deployment fraude-api --replicas=2"),
('p', "Mise à jour et retour arrière (après avoir construit et chargé une image 2.0 avec docker build puis kind load) :"),
('code', "kubectl set image deployment/fraude-api api=fraude-api:2.0\nkubectl rollout status deployment/fraude-api\nkubectl rollout history deployment/fraude-api\nkubectl rollout undo deployment/fraude-api"),

('h1', '5. Tout arrêter'),
('code', "kubectl delete -f k8s/\nkind delete cluster --name tp-mlops\ndocker rm -f fraude 2>$null"),
('p', "Garder l'image fraude-api:1.0 et le dossier fraude-api : ils servent aux TP 10 et 12. Ne pas supprimer le cluster airbyte-abctl, qui appartient à un autre projet."),

('h1', '6. Problèmes rencontrés sur ce poste'),
('table', [['Symptôme', 'Cause', 'Solution'],
           ['Docker Desktop se ferme au démarrage', 'sockets Unix périmés impossibles à supprimer', 'renommer les deux dossiers (section 2)'],
           ['« port is already allocated » sur 8000 ou 8080', 'Airbyte et Airflow utilisent ces ports', 'ports 8010 et 8090'],
           ['« The connection was closed unexpectedly » juste après docker run', 'uvicorn charge encore le modèle', 'attendre 3 à 5 s'],
           ['docker build bloqué sur pip install', 'connexion lente (50 Ko/s)', 'patienter 25 min ; ne pas modifier requirements.txt sans raison'],
           ['Pod en ImagePullBackOff', 'image absente du nœud kind (kind load interrompu)', 'refaire kind load, vérifier avec docker exec tp-mlops-control-plane crictl images'],
           ['Pod en CrashLoopBackOff', 'le service plante au démarrage (ex. mauvais chemin du modèle)', 'kubectl logs NOM_DU_POD, puis kubectl rollout undo'],
           ['kind introuvable', 'PATH pas encore rechargé après winget', 'rouvrir PowerShell'],
           ['pods "client" already exists', 'client précédent interrompu', 'kubectl delete pod client']]),
]
construire(blocs, OUT)
