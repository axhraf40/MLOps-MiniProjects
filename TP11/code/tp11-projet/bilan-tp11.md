# TP 11 - Bilan
Parcours mobile : React Native (Expo SDK 58)     Appareil : navigateur Edge en vue telephone (390 x 844)
Ports de ce poste : API 8200, Flask 5000, Django 8280, Expo web 8281, serveur muet 8298

## Contrat (etape 3)
| Champ envoye | Type   | Bornes                 |   | Champ renvoye  | Type   |
|--------------|--------|------------------------|---|----------------|--------|
| montant      | float  | > 0 et <= 1 000 000    |   | fraude         | bool   |
| anciennete   | int    | 0 a 600 (mois)         |   | probabilite    | float  |
| freq_24h     | int    | 0 a 500                |   | version_modele | string |
| nuit         | int    | 0 ou 1                 |   | id_requete     | string |
Champ inconnu refuse (extra="forbid"). En-tete X-API-Key obligatoire.
Codes : 200 prediction ; 401 cle absente ou invalide ; 422 donnees hors bornes ou mal typees ;
429 plus de 60 requetes par minute pour une cle. La page /docs ne documente que 200 et 422.
Adresse : localhost:8200 sur le poste ; 10.22.8.233:8200 (Wi-Fi) pour un telephone ; 10.0.2.2:8200 dans un emulateur.

## Flask et Django (etapes 4 a 9)
| Test                      | Flask v1                              | Flask v2                      | Django                                              |
|---------------------------|---------------------------------------|-------------------------------|-----------------------------------------------------|
| Mme Benali                | Fraude probable, 0.8899               | Fraude probable, 0.8899       | Fraude probable, 0,8899, modele 1.0.0, ref c185ca84 (Django 6.1.3) |
| montant = -5              | Transaction normale, 0.0011           | Valeur hors bornes : montant  | refuse par le formulaire (>= 0.01), API non appelee |
| montant = abc             | Tous les champs doivent etre des nombres. | idem                      | (champ number : saisie impossible)                  |
| API arretee               | (sans objet)                          | (sans objet)                  | Service de prediction indisponible, reessayez plus tard. |

## Plan de tests (etape 17)
| # | Test                  | Message attendu                          | Obtenu                                              | Capture |
|---|-----------------------|------------------------------------------|-----------------------------------------------------|---------|
| 1 | Mme Benali            | verdict, 0.8899, version, reference      | Fraude probable, 0.8899, modele 1.0.0, ref 659816cd | tp11_mob_conteneur.png |
| 2 | montant = -5          | Donnees saisies invalides.               | Donnees saisies invalides. (API : 422)              | tp11_mob_t2_moins5.png |
| 3 | mauvaise cle          | Application non autorisee.               | Application non autorisee. (API : 401)              | tp11_mob_t3_cle.png |
| 4 | conteneur arrete      | Pas de connexion / Service indisponible  | Pas de connexion au service. / Service de prediction indisponible, reessayez plus tard. | tp11_mob_t4_arrete.png, tp11_django_t4_dj6.png |
| 5 | API muette            | Le service ne repond pas, reessayez.     | Le service ne repond pas, reessayez. (8,5 s apres le clic) | tp11_mob_t5_muet.png |
| 6 | sans CORS (web)       | Pas de connexion au service.             | Pas de connexion au service. + "blocked by CORS policy" ; OPTIONS 400 | tp11_mob_t6_sanscors.png |
| 7 | Django, montant -5    | refuse, aucune ligne dans le journal     | refuse, aucune ligne POST dans docker logs          | tp11_django_t7_dj6.png |
| 8 | mode avion (tel.)     | Pas de connexion au service.             | Pas de connexion au service. (navigateur mis hors ligne, pas de telephone) | tp11_mob_t8_horsligne.png |

## Trace (etape 16)
Reference application : 659816cd     Reference Django : 8c5241b5 (Django 6.1.3)
Lignes du journal (docker logs fraude-tp11) :
    INFO: 172.17.0.1:60284 - "OPTIONS /v1/predict HTTP/1.1" 200 OK
    2026-12-03 11:34:56,805 INFO prediction id=659816cd version=1.0.0 proba=0.8899 duree_ms=24.1
    2026-12-03 11:58:14,876 INFO prediction id=8c5241b5 version=1.0.0 proba=0.8899 duree_ms=67.8
