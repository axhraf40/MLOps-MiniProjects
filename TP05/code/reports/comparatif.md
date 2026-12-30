| Approche               | F1 cl. 1 | Temps humain | Temps machine  | Cout  | Explicabilite                 | Export          |
|------------------------|----------|--------------|----------------|-------|-------------------------------|-----------------|
| Manuel (TP 3)          | 0.8669   | ~2 h         | 15 s / essai   | 0 MAD | totale (code, importances)    | MLflow          |
| FLAML 60 s             | 0.8359   | 5 min        | 60 s           | 0 MAD | bonne (journal flaml.log)     | MLflow          |
| FLAML 120 s            | 0.8636   | 5 min        | 120 s          | 0 MAD | bonne                         | MLflow          |
| Orange, Grad. Boosting | 0.837    | 45 min       | < 1 s          | 0 MAD | moyenne (widgets, matrice)    | .pkcls / .ows   |
| KNIME, Random Forest  | 0.8699   | 45 min       | 8 s            | 0 MAD | moyenne (Scorer, matrice)     | .knwf           |
| KNIME, composant AutoML| non fait | -            | -              | 0 MAD | -                             | -               |
