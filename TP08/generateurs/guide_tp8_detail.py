"""Remplace la demonstration du TP 8 du guide par les commandes detaillees, fenetre par fenetre."""
p = r'C:\mlops\rapports\guide.py'
s = open(p, encoding='utf-8-sig').read()
a = s.index("('h1', '11. TP 8 : techniques XAI'),")
b = s.index("('h1', '12. Si quelque chose coince'),")
nouveau = r"""('h1', '11. TP 8 : techniques XAI'),
('p', "Ouvrir cinq fenêtres Windows PowerShell. Les fenêtres 1 à 3 restent ouvertes jusqu'à la fin. Tout se passe dans C:\\mlops\\tp-mlops, pas dans C:\\Users\\achra\\tp-mlops."),
('p', "**Fenêtre 1 : MLflow** (http://127.0.0.1:5000)."),
('code', ACT + "\n" + SRV),
('p', "**Fenêtre 2 : Prefect** (http://127.0.0.1:4200)."),
('code', ACT + "\nprefect server start"),
('p', "**Fenêtre 3 : H2O avec Java 17** (http://127.0.0.1:54321). Attendre la ligne « Open H2O Flow in your web browser »."),
('code', ACT + "\n$env:PATH = \"C:\\mlops\\jdk\\jdk-17.0.21+9\\bin;\" + $env:PATH\n$JAR = (python -c \"import h2o, os; print(os.path.dirname(h2o.__file__))\") + \"\\backend\\bin\\h2o.jar\"\njava -jar $JAR -port 54321"),
('p', "**Fenêtre 4 : les scripts.** Ouvrir l'environnement, puis lancer les commandes une à une, dans l'ordre du tableau."),
('code', ACT),
('table', [['Étape', 'Commande', 'Résultat attendu'],
           ['1', 'python src/xai_importance.py', 'P(fraude) 0.8899, montant en tête'],
           ['2', 'python src/xai_pdp.py', 'montant 0.004 à 0.447 ; crée pdp_ice.png'],
           ['3', 'python src/xai_local.py', 'nuit +0.3677, montant +0.3555, somme 0.8899'],
           ['4', 'python src/xai_global.py', 'montant 0.1155 ; crée shap_global.png, shap_montant.png'],
           ['5', 'python src/xai_lime.py', 'montant et nuit stables sur 10 tirages'],
           ['6', 'python src/contrefactuel.py', 'de jour P = 0.098 ; montant <= 530 ; anciennete >= 92'],
           ['7', 'python src/fuite.py', 'F1 0.9323, statut_enquete 0.754'],
           ['8', 'python src/lisibles.py', 'logistique 0.7407 puis 0.8593 ; feuille 13'],
           ['9', 'python src/ebm_monotonie.py', 'EBM 0.8538 ; boosting 0.8390 puis 0.8527'],
           ['10', 'python src/equite.py', 'fausses alertes A 0.0108, B 0.0213'],
           ['11', 'python src/journaliser.py', 'explications et fiche modele journalisees'],
           ['13', 'python src/h2o_xai.py', 'environ 1 min ; modèle GBM, P(fraude) = 0.968'],
           ['14', 'python src/flow_xai.py', 'Completed, montant en tete (44%)'],
           ['14', 'python src/flow_xai.py models/model_fuite.pkl data/transactions_fuite.csv', "Failed, variables non autorisees : c'est voulu"]]),
('p', "**Fenêtre 5 : Orange (étape 12).** Coller cette ligne, sans activer de venv."),
('code', "C:\\mlops\\orange-env\\Scripts\\python.exe -m Orange.canvas C:\\mlops\\tp-mlops\\workflows\\explication-tp8.ows"),
('p', "Double-cliquer sur Explain Prediction et mettre Target class sur 1 : prédiction 0,91, valeur de base 0,11. Ouvrir aussi Feature Importance, Explain Model et ICE."),
('p', "**À montrer ensuite.**"),
('liste', ["Les images de C:\\mlops\\tp-mlops\\reports : shap_benali.png, shap_global.png, shap_montant.png, pdp_ice.png, monotonie.png, h2o_shap.png.",
           "MLflow : expérience tp8-explicabilite, dernier run, onglet Artifacts (dossier explications et MODEL_CARD.md).",
           "Prefect : onglet Runs, un run vert et un run rouge pour le flux controle-explicabilite."]),
('p', "Pour tout arrêter : Ctrl+C dans chaque fenêtre. journaliser.py et h2o_xai.py ajoutent un run à chaque lancement, et le nom du modèle H2O change : c'est normal."),

"""
s = s[:a] + nouveau + s[b:]
s = s.replace('Guide-execution-des-TP-v3.docx', 'Guide-execution-des-TP-v4.docx')
open(p, 'w', encoding='utf-8').write(s)
print('ok')
