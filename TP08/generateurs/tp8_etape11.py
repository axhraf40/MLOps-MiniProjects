"""Complete la rubrique Limites connues de la fiche modele."""
p = r'C:\mlops\tp-mlops\MODEL_CARD.md'
s = open(p, encoding='ascii').read()
s = s.replace("A COMPLETER par le binome.\n",
"""- Donnees synthetiques : le modele ne dit rien des fraudes reelles.
- Le F1 est mesure sur 1 250 transactions, dont 134 fraudes : un ecart de quelques millemes n'est pas significatif.
- 20 fraudes manquees sur 134 ; 16 fausses alertes. Le seuil de 0,5 n'est pas le seuil de moindre cout (TP 2).
- Clients recents et paiements de nuit plus souvent signales : l'anciennete agit comme variable proxy du groupe B.
- Le modele ne connait que 4 variables ; il n'a ni commercant, ni pays, ni historique du client.
- Non teste dans la duree : a surveiller si la distribution des montants change (derive).
- Les contributions LIME de freq_24h et d'anciennete changent de signe selon la graine : ne pas les communiquer.
""")
s = s.replace('Auteurs : ... - revue', 'Auteurs : binome a completer - revue')
open(p, 'w', encoding='ascii', newline='\n').write(s)
print('fiche completee')
