# TP 7 : guide de lancement

Automatiser les workflows MLOps : Prefect et Node-RED  
Date : 30 décembre 2026  
Dossier : C:\mlops\tp-mlops  

## Captures

Extraites du compte rendu, prises pendant l'exécution réelle du TP sur le poste.

![Onglet Runs : fine-prawn exécutée par le worker (Completed, 4 s, 4 tâches), avec le déploiement et le pool.](captures/01.png)

*Onglet Runs : fine-prawn exécutée par le worker (Completed, 4 s, 4 tâches), avec le déploiement et le pool.*

![Exécution winged-seal dans l'interface : état Failed, la tâche valider en rouge, rejouer_pipeline et lire_metriques en vert.](captures/02.png)

*Exécution winged-seal dans l'interface : état Failed, la tâche valider en rouge, rejouer_pipeline et lire_metriques en vert.*

![Service arrêté : ECONNREFUSED sous le nœud http request, alertes horodatées dans la barre de débogage.](captures/03.png)

*Service arrêté : ECONNREFUSED sous le nœud http request, alertes horodatées dans la barre de débogage.*


## 1. Ce qui est déjà en place

- Prefect 3.9.1 dans C:\mlops\tp-mlops\.venv ; profil local avec PREFECT_API_URL = http://127.0.0.1:4200/api ; base dans %USERPROFILE%\.prefect\prefect.db.
- flow_mlops.py : flux reentrainement-fraude (rejouer_pipeline avec 2 réessais, lire_metriques, valider avec le seuil 0.82 de params.yaml, garde-fou XAI du TP 8, notifier).
- File d'exécution pool-tp (type process) et déploiement reentrainement-fraude/hebdomadaire (cron 0 6 * * 1, identifiant 73771841-b774-467b-82d7-927549b822f3).
- Node-RED 5.0.9 (Node.js 22.16.0), dossier de travail C:\mlops\nodered-data avec deux onglets : « Réentraîner d'un clic » et « Surveiller le modèle ».
- Export des flux versionné dans nodered\flows.json ; journal des pannes reports\alertes.log.

Ports : 4200 (Prefect), 1880 (Node-RED), 5000 (MLflow), 8101 (service FLAML du TP 6). Chaque terminal Python commence par :

```powershell
cd C:\mlops\tp-mlops
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.venv\Scripts\Activate.ps1
$env:PYTHONIOENCODING = 'utf-8'
```

## 2. Terminal 1 : serveur Prefect

```powershell
prefect server start
```

Tableau de bord sur http://127.0.0.1:4200. Vérifier :

```powershell
Invoke-RestMethod http://127.0.0.1:4200/api/health          # True
```

Si le port 4200 est pris : prefect server start --port 4210, puis $env:PREFECT_API_URL = 'http://127.0.0.1:4210/api' dans chaque terminal. Le flux 1 de Node-RED appelle toujours le port 4200.

## 3. Terminal 2 : le flux de réentraînement (étapes 2 et 3)

```powershell
python flow_mlops.py
```

Résultat attendu, en 13 s quand DVC est à jour :

- rejouer_pipeline : « Data and pipelines are up to date. »
- valider : « F1 0.8636 >= 0.82 : modele accepte »
- controler : « importances : montant 0.586, freq_24h 0.283, anciennete 0.264, nuit 0.194 », puis « explications plausibles : montant en tete (44%) »
- notifier : « NOTIFICATION equipe : nouveau modele F1=0.8636 », état final Completed.

**Règle de qualité (démonstration, modifie le modèle).** Mettre max_depth: 2 dans params.yaml, relancer : la tâche valider échoue (F1 sous 0.82). Remettre 12 et relancer : DVC reprend le modèle dans son cache (« Stage 'entrainer' is cached »). Ne pas faire cette démonstration pendant qu'un autre TP utilise models\model.pkl.

## 4. Terminal 3 : worker et exécution du déploiement (étapes 4 et 5)

```powershell
prefect deployment inspect 'reentrainement-fraude/hebdomadaire'   # cron 0 6 * * 1
prefect worker start --pool pool-tp
```

Dans l'interface : Deployments, hebdomadaire, Quick run. Ou depuis le terminal 2 :

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:4200/api/deployments/73771841-b774-467b-82d7-927549b822f3/create_flow_run -ContentType 'application/json' -Body '{}'
```

L'exécution est créée en état SCHEDULED, le worker la prend et elle passe en COMPLETED en moins d'une minute.

## 5. Terminal 4 : service FLAML pour la surveillance

```powershell
$env:MLFLOW_TRACKING_URI = 'http://127.0.0.1:5000'
mlflow models serve -m 'models:/fraude-flaml@production' -p 8101 -h 127.0.0.1 --env-manager local
```

Il faut que MLflow tourne (terminal du TP 6) et que le venv soit activé.

## 6. Terminal 5 : Node-RED (étapes 6 à 9)

```powershell
cd C:\mlops\tp-mlops
node-red.cmd -u C:\mlops\nodered-data
```

Attendre « Server now running at http://127.0.0.1:1880/ » et « Started flows », puis ouvrir l'éditeur.

- Onglet « Réentraîner d'un clic » : cliquer sur le carré à gauche du nœud inject. La barre de débogage affiche l'exécution créée, état Scheduled ; le worker la termine.
- Onglet « Surveiller le modèle » : toutes les 10 s, « Transaction suspecte » dans le débogage tant que le port 8101 répond.
- Panne : Ctrl+C dans le terminal 4. Une ligne par appel dans reports\alertes.log, par exemple « 2026-12-30T21:56:55.026Z ALERTE service du modele indisponible : RequestError: connect ECONNREFUSED 127.0.0.1:8101 ».
- Relancer le service : plus d'alerte.

```powershell
Get-Content reports\alertes.log -Tail 3
```

Pour le port de l'éditeur : $env:PORT = '1890' avant node-red.cmd si 1880 est pris.

## 7. Tout arrêter

- Node-RED : Ctrl+C dans le terminal 5. Tant qu'il tourne avec le service arrêté, il ajoute une ligne à alertes.log toutes les 10 s.
- Service FLAML : Ctrl+C dans le terminal 4. Worker : Ctrl+C dans le terminal 3. Prefect : Ctrl+C dans le terminal 1.
- Le déploiement reste planifié le lundi à 6 h, mais rien ne s'exécute sans worker actif.

## 8. Problèmes rencontrés sur ce poste

| Symptôme | Cause | Solution |
|---|---|---|
| prefect config view plante avec UnicodeEncodeError | la console est en cp1252 et Prefect affiche des émojis | $env:PYTHONIOENCODING = 'utf-8' |
| rejouer_pipeline échoue « dvc introuvable » | venv non activé | activer .venv : dvc.exe est dans .venv\Scripts |
| Exécution du déploiement bloquée en Scheduled ou Late | aucun worker sur pool-tp | prefect worker start --pool pool-tp |
| PowerShell refuse node-red | script non signé | lancer node-red.cmd |
| Flux 2 : « Transaction normale » pendant une panne | ancienne règle « otherwise » du switch | deux règles explicites == 1 et == 0 et un nœud catch (déjà en place) |
| Flux 1 : ECONNREFUSED 127.0.0.1:4200 | serveur Prefect arrêté ou lancé sur un autre port | démarrer prefect server start sur 4200 |

## Résultat de la vérification du 30/12/2026

Relancé le 30 décembre 2026 avec Prefect sur 4210 (PREFECT_API_URL), Node-RED sur 1890 (PORT) et MLflow sur 5102.
- python flow_mlops.py : Completed en 13 s ; DVC à jour, F1 0.8636 accepté, garde-fou « montant en tete (44%) », notification envoyée.
- Déploiement reentrainement-fraude/hebdomadaire : cron 0 6 * * 1 ; exécution créée par l'API create_flow_run (lavender-narwhal), prise par un worker pool-tp, état final COMPLETED.
- Node-RED 5.0.9 : 16 nœuds chargés, « Started flows ». Service FLAML actif : aucune alerte. Service arrêté : 3 alertes ECONNREFUSED 127.0.0.1:8101 en 25 s dans reports/alertes.log (19 lignes avant, 22 après).
- Non rejoué : la démonstration max_depth = 2, qui réentraîne et modifie models/model.pkl (un autre TP utilisait le projet en même temps). Le flux 1 de Node-RED n'a pas été cliqué : il vise le port 4200 ; l'appel qu'il fait a été envoyé directement au serveur de test.
- Aucune modification de code pour ce TP.
