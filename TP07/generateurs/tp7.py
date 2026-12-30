import sys; sys.path.insert(0, r'C:\mlops\tools')
from rapport import construire
S = r'C:\mlops\shots\\'
OUT = r'C:\Users\achra\Music\DEPLOIMENT D APP INTELLIGENTES\TP07-compte-rendu.docx'

blocs = [
('titre', ['TP 7 : Automatiser les workflows MLOps',
           "Déploiement d'applications intelligentes, partie 5",
           'Compte rendu',
           'Binôme : à compléter',
           'Date : 4 novembre 2026',
           'Poste : Windows 11 Famille, machine « H », session « achra »',
           'Prefect 3.9.1, Node-RED 5.0.9, Node.js 22.16.0, MLflow 3.18.0, DVC 3.67.1']),

('h1', '1. Installation et serveur Prefect (étape 1)'),
('p', "Prefect s'installe dans l'environnement du projet. pip a remplacé fastapi 0.162 par 0.150 pour satisfaire Prefect ; MLflow et ses services ont continué de fonctionner. "
      "Node-RED est installé par npm install -g node-red."),
('img', S + 'tp7_01_server.png', "prefect version puis prefect server start : tableau de bord sur http://127.0.0.1:4200.", 15),

('h1', '2. Le workflow et la règle de qualité (étapes 2 et 3)'),
('p', "flow_mlops.py découpe le réentraînement en quatre tâches : rejouer_pipeline (dvc repro, deux réessais), lire_metriques, valider (seuil lu dans params.yaml) et notifier. Les paramètres sont bien 300 arbres et profondeur 12."),
('img', S + 'tp7_02_flow.png', "PREFECT_API_URL réglé, paramètres vérifiés, puis exécution garnet-cricket : F1 0,8636 >= 0,82, état Completed.", 16),
('p', "dvc repro a rejoué les trois étapes, parce que le jeu de données avait été remis en version v1 au TP 5. Avec max_depth = 2, la tâche valider lève l'exception attendue et l'exécution échoue ; "
      "remis à 12, DVC retrouve le modèle dans son cache (« Stage 'entrainer' is cached - skipping run ») et le workflow repasse au vert sans réentraîner."),
('img', S + 'tp7_03_refus.png', "ValueError: F1 0.2013 < seuil 0.82 : modele refuse, puis exécution nickel-barracuda réussie grâce au cache DVC.", 16),
('img', S + 'tp7_11_ui_echec.png', "Exécution winged-seal dans l'interface : état Failed, la tâche valider en rouge, rejouer_pipeline et lire_metriques en vert.", 16),

('h1', '3. Planification et worker (étape 4)'),
('code', "prefect work-pool create --type process pool-tp\nprefect --no-prompt deploy flow_mlops.py:reentrainement --name hebdomadaire --pool pool-tp --cron '0 6 * * 1'\nprefect worker start --pool pool-tp"),
('img', S + 'tp7_04_deploy.png', "prefect deployment inspect : déploiement hebdomadaire (id 73771841-...), cron « 0 6 * * 1 », pool pool-tp.", 16),
('img', S + 'tp7_05_worker.png', "Le worker du pool pool-tp démarré.", 15),

('h1', '4. Déclenchement depuis l\'interface (étape 5)'),
('img', S + 'tp7_08_ui_deployment.png', "Page du déploiement hebdomadaire : prochaine exécution planifiée le lundi 9 novembre 2026 à 6 h.", 16),
('img', S + 'tp7_09_ui_quickrun.png', "Bouton Run puis Quick run : « fine-prawn scheduled to start now ».", 16),
('img', S + 'tp7_10_ui_runs_apres.png', "Onglet Runs : fine-prawn exécutée par le worker (Completed, 4 s, 4 tâches), avec le déploiement et le pool.", 16),

('h1', '5. Node-RED (étape 6)'),
('p', "Node-RED est lancé avec un dossier de travail dédié (node-red -u C:\\mlops\\nodered-data) pour ne pas modifier une éventuelle configuration Node-RED existante sur le poste. L'éditeur s'affiche en français."),
('img', S + 'tp7_12_nodered.png', "Node-RED 5.0.9 : « Server now running at http://127.0.0.1:1880/ », « Started flows ».", 15),
('p', "Je n'avais pas l'autorisation de piloter la souris sur ce poste. J'ai donc décrit les deux flux en JSON, nœud par nœud avec les réglages de la fiche (tools\\nodered_flows.py), et je les ai déployés par l'API d'administration de Node-RED (POST /flows), "
      "ce qui revient à cliquer sur Déployer. Les clics sur le bouton du nœud inject et les captures sont faits dans l'éditeur réel."),

('h1', '6. Flux 1 : réentraîner d\'un clic (étape 7)'),
('p', "Nœuds : inject « Lancer le réentraînement » (payload {}), http request POST vers /api/deployments/73771841-b774-467b-82d7-927549b822f3/create_flow_run, change « Résumé » en JSONata, debug « Réponse de Prefect »."),
('img', S + 'tp7_13_nodered_flux1.png', "Après un clic : « Exécution terrific-camel créée, état : Scheduled » dans la barre de débogage.", 16),
('img', S + 'tp7_13b_worker_log.png', "Journal du worker : terrific-camel exécutée, F1 0,8636 accepté, notification, Completed.", 16),

('h1', '7. Flux 2 : surveiller le modèle en service (étape 8)'),
('p', "Le service FLAML du TP 6 tourne sur le port 8101. Toutes les 10 secondes, le flux envoie la transaction suspecte ; le switch a deux règles explicites, == 1 et == 0, sans « otherwise ». "
      "Un nœud catch limité au nœud http request reçoit les erreurs d'appel, les horodate et les écrit dans reports/alertes.log."),
('img', S + 'tp7_14_nodered_flux2_normal.png', "Service en marche : « Transaction suspecte : 8500 MAD la nuit » toutes les 10 s.", 16),
('img', S + 'tp7_15_nodered_flux2_panne.png', "Service arrêté : ECONNREFUSED sous le nœud http request, alertes horodatées dans la barre de débogage.", 16),
('img', S + 'tp7_16_alertes_export.png', "reports/alertes.log (11 alertes pendant la panne, aucune après la relance), export de flows.json et commit.", 16),
('p', "Pendant la panne, une ligne par appel : « 2026-11-04T19:13:31.735Z ALERTE service du modele indisponible : RequestError: connect ECONNREFUSED 127.0.0.1:8101 ». "
      "Après la relance du service, aucune alerte en 30 secondes."),

('h1', '8. Versionner le flux (étape 9)'),
('p', "L'export de tous les flux (le menu Exporter > tous les flux, ou GET /flows) est enregistré dans nodered/flows.json et commité avec flow_mlops.py (commit b5fda9d). "
      "Dans le JSON, chaque nœud a son type, son nom, ses réglages et ses liens (wires) ; on y retrouve l'URL de Prefect et les deux valeurs du switch (\"v\": \"1\" et \"v\": \"0\")."),
('table', [['Critère', 'Prefect', 'Node-RED', 'Chaîne CI (GitHub Actions, GitLab CI)'],
           ['Déclenchement', 'cron, appel d\'API, clic dans l\'interface', 'bouton, minuterie, erreur, requête HTTP', 'push, pull request, tag'],
           ['Qui modifie', 'un développeur Python', 'toute personne qui a accès à l\'éditeur', 'un développeur, par commit et revue'],
           ['En cas d\'échec', 'réessais, état Failed, tâche fautive identifiée', 'nœud catch, alerte, journal', 'build rouge, fusion bloquée'],
           ['Versionnement', 'code Python dans Git', 'export JSON dans Git', 'fichier YAML dans Git'],
           ['Adapté à', 'traitements récurrents écrits en Python', 'brancher des traitements sur des événements', 'valider le code à chaque modification']]),
('p', "Prefect exécute et surveille des traitements récurrents écrits en Python ; Node-RED les branche sur des événements sans code ; une chaîne CI valide le code à chaque modification. Le tableau est aussi dans reports/tp7_synthese.md."),

('h1', '9. Réponses aux questions'),
('p', "**1. Rôles.** L'orchestrateur exécute un traitement découpé en tâches, gère les dépendances, les réessais, la planification et garde l'historique de chaque exécution. "
      "L'outil low-code relie des événements (un bouton, une minuterie, une erreur) à des actions, sans programmer. La chaîne d'intégration continue réagit aux changements du code : tests, construction, déploiement."),
('p', "**2. Échec un lundi à 6 h.** Sans alerte, l'équipe l'apprend en ouvrant l'interface Prefect : exécution en rouge, tâche fautive, journal et message d'erreur. "
      "Il faut une notification : une automatisation Prefect sur l'état Failed, ou un flux Node-RED qui interroge l'API /flow_runs/filter et envoie un message ou écrit un incident, comme le flux 2."),
('p', "**3. Réessais.** rejouer_pipeline peut échouer pour une cause passagère (fichier verrouillé, disque, réseau vers le stockage DVC) : réessayer a une chance de réussir. "
      "valider échoue parce que le F1 est sous le seuil ; relancer donnerait le même F1, et un réessai ne ferait que retarder l'alerte."),
('p', "**4. Le bouton.** Risques : réentraînements en rafale qui saturent la machine, déclenchement par une personne non autorisée, pas de trace de qui a cliqué. "
      "Protections : authentification sur l'éditeur et sur l'API Prefect (adminAuth dans settings.js), limite de concurrence sur le déploiement, journalisation de l'auteur, et la règle de validation qui empêche toujours un mauvais modèle d'être promu."),
('p', "**5. La règle « otherwise ».** En panne, le nœud http request transmet quand même un message qui contient le texte de l'erreur ; ce message ne vaut ni 1 ni 0 et tombe dans « otherwise », affiché comme « Transaction normale ». "
      "J'ai mis deux règles explicites et un catch pour traiter la panne à part. Leçon : une surveillance doit être testée en provoquant la panne, et un cas non prévu ne doit jamais être classé comme normal."),
('p', "**6. Interface graphique ou fichier.** Avantages : rapide, lisible pour un profil métier, test immédiat. Risques : modifications non tracées faites directement en production, pas de revue, configuration qui n'existe que sur un serveur. "
      "L'export JSON permet de versionner, mais un diff de JSON est difficile à relire, les identifiants de nœuds changent, et les secrets (flows_cred.json) ne doivent pas partir dans Git."),
('p', "**7. Autre déclencheur.** Une dérive des données ou une baisse de performance : par exemple le taux de transactions prédites frauduleuses qui sort de sa plage habituelle, ou un nouveau fichier de données poussé par DVC. "
      "Je le détecterais avec un flux qui calcule ces indicateurs à intervalle régulier et appelle create_flow_run quand un seuil est franchi."),

('h1', '10. Livrables'),
('liste', ["flow_mlops.py et nodered/flows.json commités (figure 15).",
           "Prefect : exécution réussie et exécution échouée (figures 2, 3, 4 et 9), planification (figures 5, 6 et 7).",
           "Node-RED : flux 1 après un clic, flux 2 avant et pendant la panne (figures 11, 13 et 14).",
           "reports/alertes.log et reports/tp7_synthese.md."]),
]
construire(blocs, OUT)

