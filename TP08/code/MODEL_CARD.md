# Fiche modele - detection-fraude (foret du TP 3)
## Usage prevu
Signaler une transaction pour verification humaine. Le client recoit une raison et un contrefactuel.
## Usages exclus
Blocage definitif sans revue humaine (loi 09-08, art. 11). Octroi de credit.
## Donnees
transactions.csv, 5 000 lignes, 11,4 % de fraudes, version DVC du TP 4.
## Performances (test, 1 250 transactions)
F1 0.8636 - precision 0.8769 - rappel 0.8507.
## Explicabilite
SHAP (TreeExplainer) par decision ; graphiques globaux journalises dans MLflow.
Variables les plus influentes : montant, puis anciennete, nuit, freq_24h.
## Equite (groupe A/B fictif du TP)
Fausses alertes : A 1,08 % ; B 2,13 %. Variable proxy identifiee : anciennete.
## Alternatives interpretables mesurees
Logistique + log(montant) : F1 0.8593. EBM : F1 0.8538.
## Limites connues
- Donnees synthetiques : le modele ne dit rien des fraudes reelles.
- Le F1 est mesure sur 1 250 transactions, dont 134 fraudes : un ecart de quelques millemes n'est pas significatif.
- 20 fraudes manquees sur 134 ; 16 fausses alertes. Le seuil de 0,5 n'est pas le seuil de moindre cout (TP 2).
- Clients recents et paiements de nuit plus souvent signales : l'anciennete agit comme variable proxy du groupe B.
- Le modele ne connait que 4 variables ; il n'a ni commercant, ni pays, ni historique du client.
- Non teste dans la duree : a surveiller si la distribution des montants change (derive).
- Les contributions LIME de freq_24h et d'anciennete changent de signe selon la graine : ne pas les communiquer.
## Revue
Auteurs : binome a completer - revue prevue dans 6 mois.
