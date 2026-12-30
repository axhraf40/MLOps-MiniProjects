"""Ajoute le TP 8 au guide d'execution et a ses explications."""
p = r'C:\mlops\rapports\guide.py'
s = open(p, encoding='utf-8-sig').read()
nouveau = r"""('h1', '11. TP 8 : techniques XAI'),
('p', "Terminal de travail et serveur MLflow démarré. Tout se lance depuis C:\\mlops\\tp-mlops."),
('code', "python src/xai_importance.py\npython src/xai_local.py\npython src/xai_lime.py\npython src/contrefactuel.py\npython src/fuite.py\npython src/lisibles.py\npython src/ebm_monotonie.py\npython src/equite.py"),
('table', [['Commande', 'Résultat attendu'],
           ['xai_importance.py', 'P(fraude) 0.8899, montant en tête'],
           ['xai_local.py', 'nuit +0.3677, montant +0.3555, somme 0.8899'],
           ['xai_lime.py', 'montant et nuit stables, signes variables sur les deux autres'],
           ['contrefactuel.py', 'de jour P = 0.098, montant <= 530, anciennete >= 92'],
           ['fuite.py', 'F1 0.9323, statut_enquete 0.754'],
           ['lisibles.py', 'logistique 0.7407 puis 0.8593'],
           ['ebm_monotonie.py', 'EBM 0.8538, boosting 0.8390 puis 0.8527'],
           ['equite.py', 'fausses alertes A 0.0108, B 0.0213']]),
('p', "À montrer : les images de reports/ (shap_benali.png, shap_global.png, pdp_ice.png, monotonie.png), puis dans MLflow l'expérience tp8-explicabilite, onglet Artifacts."),
('p', "**Orange.** Le workflow s'ouvre et s'exécute seul. Double-cliquer sur Explain Prediction et vérifier que Target class vaut 1 : prédiction 0,91, valeur de base 0,11."),
('code', "C:\\mlops\\orange-env\\Scripts\\python.exe -m Orange.canvas C:\\mlops\\tp-mlops\\workflows\\explication-tp8.ows"),
('p', "**H2O.** Démarrer H2O comme au TP 6, puis python src/h2o_xai.py. Résultat attendu : un modèle GBM (pas de XGBoost sous Windows) et P(fraude) = 0.968."),
('p', "**Prefect.** Serveur Prefect démarré comme au TP 7."),
('code', "python src/flow_xai.py\npython src/flow_xai.py models/model_fuite.pkl data/transactions_fuite.csv"),
('p', "Résultats attendus : Completed avec « montant en tete (44%) », puis Failed avec « variables non autorisees : ['statut_enquete'] ». Dans l'interface Prefect, un run vert et un rouge."),

('h1', '12. Si quelque chose coince'),"""
assert "('h1', '11. Si quelque chose coince')," in s and 'TP 8 : techniques' not in s
s = s.replace("('h1', '11. Si quelque chose coince'),", nouveau)
s = s.replace("projet commun des TP 1 à 7", "projet commun des TP 1 à 8").replace("(TP 1 à 7)", "(TP 1 à 8)")
s = s.replace("tp-mlops pour les TP 1 à 7", "tp-mlops pour les TP 1 à 8")
open(p, 'w', encoding='utf-8').write(s)

p = r'C:\mlops\rapports\guide_explications.py'
s = open(p, encoding='utf-8').read()
ajout = '''
'11. TP 8 : techniques XAI': (
 "Un modèle qui bloque un paiement doit pouvoir dire pourquoi. Le TP explique les décisions de la forêt du TP 3 sur un dossier fil rouge, Mme Benali (1 800 MAD, de nuit, 30 mois d'ancienneté), puis mesure ce que coûtent les modèles lisibles et si le modèle traite les groupes de la même façon.",
 ["**Global ou local.** L'importance par permutation, les PDP/ICE et le SHAP global décrivent le modèle entier. SHAP local et LIME expliquent une seule décision.",
  "**SHAP.** Il répartit l'écart entre la moyenne du modèle et la prédiction : 0,1153 + contributions = 0,8899. Pour Mme Benali, nuit +0,37 et montant +0,36.",
  "**LIME.** Il approche le modèle autour du dossier, et le résultat dépend du tirage : on ne communique que ce qui reste stable sur plusieurs graines.",
  "**Contrefactuel.** Il dit ce qu'il aurait fallu changer : de jour, P tombe à 0,098. Il doit être actionnable, ce qui exclut « ayez 92 mois d'ancienneté ».",
  "**Fuite de données.** Une colonne connue seulement après l'enquête donne un F1 de 0,93 ; l'importance par permutation la dénonce.",
  "**Modèles lisibles.** La logistique avec log(montant) atteint 0,8593 contre 0,8636 pour la forêt. L'EBM donne une explication exacte, la monotonie empêche les effets absurdes, et un substitut peut tromper : 92 % d'accord global, 57 % sur les fraudes.",
  "**Équité.** Le modèle ne voit pas le groupe, mais l'ancienneté joue le rôle de variable proxy : le groupe B a deux fois plus de fausses alertes.",
  "**Fiche modèle et garde-fou.** MODEL_CARD.md documente usages, limites et équité. Prefect refuse automatiquement un modèle dont les explications sont suspectes."],
 "Une explication ne vaut que si l'on sait quel modèle elle décrit. Les cinq outils ne donnent pas la même probabilité (0,89 à 0,98), mais tous désignent le montant et la nuit. Orange a été piloté par script. Sous Windows, H2O n'a pas XGBoost : le modèle expliqué est un GBM."),
'''
i = s.rindex('}')
s = s[:i] + ajout.lstrip('\n') + s[i:]
open(p, 'w', encoding='utf-8').write(s)
print('guide mis a jour')
