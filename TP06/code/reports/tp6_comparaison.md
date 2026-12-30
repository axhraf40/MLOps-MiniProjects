| Critere              | Manuel (TP 3) | H2O AutoML                       | FLAML        |
|----------------------|---------------|----------------------------------|--------------|
| F1 sur le jeu test   | 0.8669        | 0.8613                           | 0.8359       |
| Modele retenu        | foret 500/16  | Stacked Ensemble (AllModels)     | LightGBM     |
| Latence mediane      | 40 ms (p95 59) | 48 a 52 ms (p95 66 a 69 ms)      | 9.5 a 9.6 ms |
| Taille du modele     | 21.2 Mo (skops)| 5.2 Mo (dossier MLflow)          | 43 Ko        |
| Dependances en prod  | Python        | Python + Java 17 + serveur H2O   | Python       |
| Explicabilite        | importances   | ensemble de 11 modeles           | importances  |
