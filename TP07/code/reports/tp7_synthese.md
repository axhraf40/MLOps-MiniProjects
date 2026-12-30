| Critere                     | Prefect                                  | Node-RED                                      | Chaine CI (GitHub Actions, GitLab CI)      |
|-----------------------------|------------------------------------------|-----------------------------------------------|--------------------------------------------|
| Ce qui declenche            | planification cron, appel API, clic UI   | evenement : bouton, minuterie, erreur, HTTP   | push, pull request, tag sur le depot       |
| Qui peut modifier           | un developpeur Python (flow_mlops.py)    | toute personne ayant acces a l'editeur        | un developpeur, par commit et revue        |
| En cas d'echec              | reessais, etat Failed, tache fautive     | noeud catch, alerte, journal (alertes.log)    | build rouge, merge bloque, notification    |
| Versionnement               | code Python dans Git                     | export JSON (nodered/flows.json) dans Git     | fichier YAML du pipeline dans Git          |
| Adapte a                    | traitements recurrents en Python         | brancher des traitements sur des evenements   | valider le code a chaque modification      |
