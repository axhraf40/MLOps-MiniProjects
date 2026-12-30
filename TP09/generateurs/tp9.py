import sys; sys.path.insert(0, r'C:\mlops\tools')
from rapport import construire
S = r'C:\mlops\shots\tp9\\'
OUT = r'C:\Users\achra\Music\DEPLOIMENT D APP INTELLIGENTES\TP09-compte-rendu.docx'

blocs = [
('titre', ['TP 9 : Conteneuriser un modèle avec Docker et le déployer sur Kubernetes',
           "Déploiement d'applications intelligentes, partie 7",
           'Compte rendu',
           'Binôme : à compléter',
           'Date : 3 décembre 2026',
           'Poste : Windows 11 Famille, machine « H », session « achra »',
           'Docker 29.4.0 (Docker Desktop 4.69.0), kind 0.33.0, kubectl 1.34.1, nœud Kubernetes 1.32.2, Python 3.12.16 dans l\'image']),

('h1', '1. Mise en place'),
('p', "Le service de détection de fraude est rangé dans C:\\mlops\\tp-mlops\\fraude-api, avec une copie du modèle du TP 3 (forêt aléatoire, scikit-learn 1.9.1). "
      "Avant de commencer, le modèle donne 0,8899 pour Mme Benali dans l'environnement Python du projet. Ce chiffre sert de contrôle à chaque étape."),
('p', "**Difficulté réelle : Docker Desktop ne démarrait plus.** Il s'arrêtait au lancement avec « removing stale socket ... The file cannot be accessed by the system ». "
      "Deux fichiers socket Unix laissés par un arrêt brutal (Docker\\run\\userAnalyticsOtlpHttp.sock et docker-secrets-engine\\engine.sock) ne pouvaient plus être supprimés, ni par del ni par fsutil. "
      "Renommer les deux dossiers qui les contiennent a suffi : Docker les recrée vides au démarrage. kind a été installé avec winget (v0.33.0) ; kubectl 1.34.1 était fourni par Docker Desktop."),
('p', "**Écarts avec la fiche, imposés par le poste.** Le Docker de cette machine fait tourner d'autres projets (Airbyte, Airflow, MinIO) qui occupent les ports 8000, 8001 et 8080. "
      "Le conteneur est donc publié sur le port 8010 (-p 8010:8000) et le tunnel kubectl sur 8090 (8090:80). Les commandes docker ps sont filtrées sur les conteneurs du TP pour rester lisibles. "
      "La connexion Internet mesurée était d'environ 50 Ko/s : l'image de nœud par défaut de kind n'a pas été téléchargée, le cluster utilise l'image kindest/node v1.32.2 déjà présente."),

('h1', '2. Partie A : premiers conteneurs (étape 1)'),
('img', S + 'tp9_01_premiers_conteneurs.png', 'Python 3.11.16 sur le poste, Python 3.12.16 dans le conteneur ; conteneur essai arrêté puis supprimé.', 16),
('p', "Le même ordinateur exécute deux Python différents : 3.11.16 pour le projet, 3.12.16 dans l'image python:3.12-slim (45,5 Mo compressés). "
      "Sans --rm, le conteneur essai reste listé par docker ps -a avec le statut Exited (0) jusqu'au docker rm."),

('h1', '3. Projet, service, dépendances et Dockerfile (étapes 2 à 5)'),
('img', S + 'tp9_02_projet.png', 'Version de scikit-learn du modèle (1.9.1) et création du dossier fraude-api.', 14),
('p', "Les fichiers api/main.py, api/client.py, requirements.txt, Dockerfile et .dockerignore ont été écrits avec les blocs @' ... '@ de la fiche, en -Encoding ascii. requirements.txt fige les cinq versions :"),
('code', "fastapi==0.162.0\nuvicorn==0.54.0\nscikit-learn==1.9.1\npandas==3.1.0\njoblib==1.6.0"),
('code', "FROM python:3.12-slim\nWORKDIR /app\nCOPY requirements.txt .\nRUN pip install --no-cache-dir -r requirements.txt\nCOPY api/ ./api/\nCOPY models/ ./models/\nEXPOSE 8000\nCMD [\"uvicorn\", \"api.main:app\", \"--host\", \"0.0.0.0\", \"--port\", \"8000\"]"),

('h1', '4. Construire, lancer et tester l\'image (étapes 6 et 7)'),
('img', S + 'tp9_06_build.png', 'docker build -t fraude-api:1.0 . : 1 502,3 s, dont 1 375,5 s pour pip install.', 16),
('p', "**Difficulté réelle.** Une première construction est restée bloquée plus de 3 heures sur pip install (10 943 s affichées) puis Docker s'est arrêté. "
      "Relancée, elle a abouti en 1 502,3 s. L'installation des bibliothèques en prend 1 375,5 s, soit 92 % : c'est le téléchargement à 50 Ko/s. "
      "L'image fraude-api:1.0 pèse 691 Mo sur disque et 157 Mo compressés, identifiant e8530bab51ba."),
('img', S + 'tp9_07_conteneur.png', 'Conteneur fraude sur le port 8010 : /health, prédiction 0,8899 pour Mme Benali, 422 pour une requête incomplète.', 16),
('p', "**Difficulté réelle.** Au premier essai, les deux appels lancés 4 s après docker run ont échoué (« The connection was closed unexpectedly ») : uvicorn n'écoutait pas encore. "
      "La capture attend maintenant que /health réponde : 2,1 à 3,4 s selon les essais, le temps de charger pandas, scikit-learn et le modèle de 8 Mo. "
      "Le service renvoie bien probabilite = 0.8899, et le champ hote contient l'identifiant du conteneur. La requête sans « nuit » est refusée avec le code 422 par la validation Pydantic."),
('img', S + 'tp9_07_docs.png', 'Page /docs : POST /predict, Try it out avec le dossier de Mme Benali, réponse 200 et probabilité 0,8899.', 12),

('h1', '5. Observer et nettoyer le conteneur (étape 8)'),
('img', S + 'tp9_08_observer.png', 'docker logs, version de scikit-learn dans le conteneur, contenu de /app, docker stats, arrêt et suppression.', 16),
('p', "Les journaux montrent chaque appel, dont le 422. Le conteneur utilise 159,6 Mio de mémoire et 0,15 % de processeur au repos. "
      "Après docker stop il reste listé (Exited (0)) ; après docker rm la liste est vide, mais l'image reste disponible."),

('h1', '6. Ordre des instructions et cache (étape 9)'),
('img', S + 'tp9_09a_bon_ordre.png', 'Bon ordre, après modification du code : étapes 2 à 4 en CACHED, 5,4 s.', 15),
('img', S + 'tp9_09b_mauvais_1.png', 'Dockerfile.mauvais, première construction : 985,3 s, dont 930,4 s de pip install.', 15),
('img', S + 'tp9_09c_mauvais_2.png', 'Dockerfile.mauvais après modification du code : 380,4 s, pip install refait (351,7 s).', 15),
('table', [['Construction après une modification de api/main.py', 'Durée totale', 'pip install'],
           ['Dockerfile du cours (requirements.txt copié d\'abord)', '5,4 s', 'repris du cache'],
           ['Dockerfile.mauvais (COPY . . avant pip install)', '380,4 s', '351,7 s']]),
('p', "La modification d'une ligne de commentaire coûte 5,4 s avec le bon ordre et 380,4 s avec le mauvais, soit 70 fois plus. Les deux lignes « # modification » et Dockerfile.mauvais ont ensuite été supprimés, ainsi que les images 1.1 et mauvais."),

('h1', '7. Transporter l\'image sans registre (étape 10)'),
('img', S + 'tp9_10_save_load.png', 'docker save, suppression, docker load : même identifiant e8530bab51ba avant et après.', 15),
('p', "Le fichier fraude-api-1.0.tar pèse 150,0 Mo. Il a été écrit dans tp-mlops et non dans fraude-api, pour ne pas entrer dans le contexte du Dockerfile.mauvais (COPY . .) qui tournait au même moment. "
      "Après docker rmi puis docker load, l'image a le même identifiant : c'est la même image, octet pour octet."),

('h1', '8. Partie B : cluster kind et déploiement (étapes 11 à 13)'),
('img', S + 'tp9_11_cluster.png', 'kind create cluster avec l\'image kindest/node:v1.32.2 locale, puis kind load de fraude-api:1.0.', 15),
('p', "Le nœud est d'abord NotReady (26 s), comme l'annonce la fiche, puis Ready. Les deux fichiers YAML de la fiche (k8s/deployment.yaml et k8s/service.yaml) ont été écrits sans modification."),
('img', S + 'tp9_13a_deploiement.png', 'kubectl apply puis kubectl get pods -w : ContainerCreating, 0/1 Running, puis 1/1 après 15 s.', 15),
('img', S + 'tp9_13b_describe.png', 'Événements du pod : trois « Readiness probe failed » pendant le démarrage, puis journaux uvicorn.', 16),
('p', "Le Service fraude-api reçoit l'adresse interne 10.96.83.80 sur le port 80. Pendant 3 s, la sonde /health échoue (connection refused) et le pod reste à 0/1 : aucune requête ne lui est envoyée."),

('h1', '9. Appeler le service et répartir les requêtes (étapes 14 et 15)'),
('img', S + 'tp9_14_port_forward.png', 'Tunnel kubectl port-forward sur le port 8090 : 0,8899 dans Kubernetes, hote = nom d\'un pod.', 16),
('img', S + 'tp9_15_repartition.png', 'Client dans le cluster pendant 10 s : 105 réponses, 54 et 51 par pod, 0 erreur.', 16),

('h1', '10. Évolutivité et auto-réparation (étapes 16 et 17)'),
('img', S + 'tp9_16_quatre_pods.png', 'Passage à 4 pods : les deux nouveaux sont prêts en 16 s ; 73 réponses réparties 27, 11, 16 et 19.', 16),
('img', S + 'tp9_17_auto_reparation.png', 'Suppression du pod 6rmxs : le pod 94rbh est créé aussitôt (7 s), puis retour à 2 pods.', 15),
('p', "Personne n'a relancé de pod à la main : le Deployment a vu 3 pods au lieu des 4 demandés et en a créé un. Le nouveau pod passe de 0/1 à 1/1 en moins de 19 s."),

('h1', '11. Mise à jour progressive vers la version 2.0 (étape 18)'),
('img', S + 'tp9_18a_version2.png', 'VERSION = "2.0", construction en 5 couches CACHED, chargement dans kind.', 15),
('img', S + 'tp9_18b_rollout.png', 'kubectl set image puis rollout status : les pods sont remplacés un par un ; révisions 1 et 2.', 15),
('img', S + 'tp9_18c_client.png', 'Client pendant la mise à jour : v1.0 et v2.0 répondent ensemble pendant 16 s, puis seule v2.0.', 16),
('p', "Le client a reçu 370 réponses : 202 des pods 1.0, 168 des pods 2.0. Il a compté **3 erreurs**, entre 12:00:05 et 12:00:13, avant qu'un pod 2.0 ne réponde et avant qu'un ancien pod ne soit arrêté. "
      "À 12:00:07, une seule requête a abouti en 2 s. Ce sont des dépassements du délai de 2 s du client, pendant que le nouveau pod chargeait ses bibliothèques sur un poste déjà chargé "
      "(Airbyte, Airflow et les tests du TP 11 tournaient en même temps). Pendant les 16 s de cohabitation des deux versions, le client n'a compté aucune erreur."),

('h1', '12. Version en panne et retour arrière (étape 19)'),
('img', S + 'tp9_19a_version_panne.png', 'Version 2.1 avec le mauvais chemin models/modele.pkl, construite puis envoyée au cluster.', 15),
('p', "**Difficulté réelle.** Le PC s'est mis en veille pendant le kind load de la version 2.1 (capture terminée après 10 923 s). L'image n'est jamais arrivée sur le nœud : au premier essai, le pod 2.1 est resté en ImagePullBackOff, "
      "parce que imagePullPolicy: IfNotPresent cherche alors l'image sur Docker Hub. Le retour arrière a fonctionné (342 réponses, 0 erreur), mais ce n'était pas la panne voulue. Après un nouveau kind load, vérifié avec crictl images, l'étape a été refaite."),
('img', S + 'tp9_19x_imagepull.png', 'Premier essai : ImagePullBackOff, l\'image 2.1 n\'était pas sur le nœud.', 13),
('img', S + 'tp9_19b_rollback.png', 'Deuxième essai : pod 2.1 en Error (2 redémarrages), FileNotFoundError, rollout undo, révisions 1, 5 et 6.', 15),
('img', S + 'tp9_19c_client.png', 'Client pendant la panne et le retour arrière : 335 réponses, toutes en v2.0, 0 erreur.', 16),
('p', "Le pod 2.1 plante au chargement du modèle, Kubernetes le relance (2 redémarrages en 40 s, statut Error puis CrashLoopBackOff). Comme /health ne répond jamais, la readinessProbe ne le déclare jamais prêt : "
      "il ne reçoit aucune requête et le rollout reste bloqué à « 1 out of 2 ». Les deux pods 2.0 servent seuls. rollout undo crée la révision 6, copie de la 5 (la 2.0)."),

('h1', '13. Nettoyage (étape 20)'),
('img', S + 'tp9_20_nettoyage.png', 'Suppression du déploiement, du cluster, des images 2.0 et 2.1 et du fichier .tar ; contenu final de fraude-api.', 15),
('img', S + 'tp9_20b_verif.png', 'Vérification : plus de cluster tp-mlops, image fraude-api:1.0 conservée, .tar supprimé.', 15),
('p', "api/main.py est revenu à VERSION = \"1.0\" et models/model.pkl. L'image fraude-api:1.0 et le dossier fraude-api sont gardés pour les TP 10 et 12. Le cluster airbyte-abctl, qui n'appartient pas au TP, n'a pas été touché. "
      "Le dossier est commité (commit 9711967), sans model.pkl ni .tar."),

('h1', '14. Réponses aux questions'),
('p', "**1. Image et conteneur.** L'image python:3.12-slim est un modèle figé, téléchargé une fois (étape 1). Chaque docker run crée à partir d'elle un conteneur, un processus isolé qui vit, s'arrête (Exited) et se supprime sans changer l'image. "
      "Après une modification de api/main.py, le conteneur en marche ne voit rien : il faut reconstruire l'image (docker build), arrêter et supprimer l'ancien conteneur, puis en lancer un nouveau."),
('p', "**2. Le signe ==.** Il fige la version exacte, pour que l'image construite aujourd'hui et dans six mois contienne les mêmes bibliothèques. Sans version, pip installerait la dernière scikit-learn. "
      "Le modèle picklé avec la 1.9.1 pourrait alors refuser de se charger ou donner une autre probabilité que 0,8899, avec au mieux un avertissement InconsistentVersionWarning."),
('p', "**3. Durées de reconstruction.** 5,4 s dans le bon ordre, 380,4 s dans le mauvais. Chaque instruction produit une couche, mise en cache avec une empreinte de ses entrées. "
      "Dans le bon ordre, COPY requirements.txt n'a pas changé, donc pip install est repris du cache et seules les couches COPY api/ et suivantes sont refaites. "
      "Avec COPY . . en premier, toute modification du code change cette couche et invalide toutes les suivantes : pip install recommence."),
('p', "**4. RUN, CMD, --host, EXPOSE.** RUN s'exécute pendant la construction et son résultat est enregistré dans l'image (les bibliothèques). CMD est la commande lancée au démarrage de chaque conteneur. "
      "--host 0.0.0.0 fait écouter uvicorn sur toutes les interfaces du conteneur ; avec 127.0.0.1, il n'accepterait que les connexions venues de l'intérieur du conteneur. "
      "EXPOSE 8000 ne fait que documenter le port : c'est -p 8010:8000 qui a rendu le service joignable depuis le poste."),
('p', "**5. Deployment, Service, étiquette.** Le Deployment maintient le nombre de pods demandé à partir d'une image et gère les mises à jour. Le Service donne une adresse stable (http://fraude-api, 10.96.83.80) et répartit les requêtes. "
      "L'étiquette app: fraude-api relie les deux aux pods. Avec un selector app: fraude, le Service ne trouverait aucun pod : il n'aurait aucun point d'accès et chaque requête du client échouerait, alors que les pods tournent."),
('p', "**6. 0/1 avant 1/1.** Le conteneur démarre (Running) mais la readinessProbe sur /health échoue tant que le modèle n'est pas chargé (3 échecs observés à l'étape 13). "
      "Sans readinessProbe, le pod 2.1 aurait été considéré prêt dès son lancement : le Service lui aurait envoyé une partie des requêtes, qui auraient échoué en connexion refusée pendant chaque redémarrage."),
('p', "**7. Erreurs pendant la mise à jour.** 3 erreurs sur 373 requêtes, toutes des dépassements du délai de 2 s pendant le démarrage d'un pod, sur un poste chargé (section 11). "
      "La ligne preStop fait attendre 5 s un pod avant qu'il reçoive l'arrêt : le temps que le Service le retire de sa liste, pour que les requêtes déjà envoyées vers lui soient servies. La variante sans preStop n'a pas été mesurée."),
('p', "**8. Avantages et mesures obtenues.**"),
('table', [['Avantage', 'Mesure obtenue'],
           ['Cohérence', '0,8899 sur le poste (Python 3.11), dans Docker (/predict et /docs, Python 3.12) et dans Kubernetes (port-forward)'],
           ['Portabilité', 'Image sauvée dans un .tar de 150 Mo puis rechargée avec le même identifiant e8530bab51ba ; même image chargée dans kind'],
           ['Évolutivité', '2 pods (54/51 réponses), 4 pods prêts en 16 s (27/11/16/19), pod supprimé recréé en 7 s, 0 erreur']]),

('h1', '15. Livrables'),
('liste', ["Dossier fraude-api (api/, requirements.txt, Dockerfile, .dockerignore, k8s/), commit 9711967 dans C:\\mlops\\tp-mlops.",
           "Captures 0,8899 dans Docker (figures 4 et 5) et dans Kubernetes (figure 14).",
           "Durées de reconstruction : 5,4 s et 380,4 s (section 6).",
           "kubectl get pods avant et après la suppression d'un pod (figure 17).",
           "Sortie du client pendant la mise à jour (figure 20) et pendant la version en panne (figure 24).",
           "Réponses aux questions et tableau avantage / mesure (section 14)."]),
]
construire(blocs, OUT)
