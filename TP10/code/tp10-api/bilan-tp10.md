# TP 10 - Bilan

Poste : Windows 11, Python 3.11 (.venv du projet), fastapi 0.150.0, uvicorn 0.54.0.
Ports utilises ici : 8100 (au lieu de 8000), 8101 (au lieu de 8001), 9101 (au lieu de 9001),
8181/8182 (au lieu de 8081/8082) ; 5000, 8443 et 9443 inchanges. Adresse 127.0.0.1 au lieu de localhost.

## Mesures (etapes 6 et 7)
| Mesure                          | req/s | mediane  | p95       |
|---------------------------------|-------|----------|-----------|
| Modele charge une seule fois    | 13    | 61.6 ms  | 139.6 ms  |
| Modele recharge a chaque appel  | 7     | 132.4 ms | 258.6 ms  |
| 1 processus, 20 clients         | 22    | 771.9 ms | 1753.9 ms |
| 2 processus, 20 clients         | 48    | 393.8 ms | 816.0 ms  |

## Securite (etapes 9 a 16)
| Pratique             | Attaque            | Brouillon                         | Version securisee                    |
|----------------------|--------------------|-----------------------------------|--------------------------------------|
| 1 HTTPS              | espion             | cle admin et dossier lus en clair | octets chiffres (TLS), 200 quand meme |
| 2 Cle d'API          | dictionnaire       | cle trouvee en 11 essais          | 14 essais, 14 refus 401              |
| 3 Secrets            | docker history     | CLE_API = "admin" dans le code ; image mauvaise : API_KEY lisible | aucune cle dans le code ni l'image |
| 4 Validation         | entrees piegees    | 3 x 200 absurdes, 3 x 500         | 6 x 422                              |
| 5 Limite de debit    | 100 requetes       | 100 x 200 en 2.8 s                | 52 x 200, 48 x 429                   |
| 6 Erreurs discretes  | montant = abc      | 500, 4804 caracteres de trace     | 422, 151 caracteres                  |
| 7 Sans privileges    | touch dans models/ | root, fichier cree                | app, Permission denied               |
| 8 Journal            | lecture des logs   | cle=admin et dossier, 111 lignes  | id, version, proba, duree ; 14 x 401, 8 x 422, 49 x 429 |
