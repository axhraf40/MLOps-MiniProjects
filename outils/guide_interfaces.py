"""Ajoute au guide la section sur le lancement des interfaces."""
p = r'C:\mlops\rapports\guide.py'
s = open(p, encoding='utf-8-sig').read()
bloc = r"""('h2', 'Lancer les interfaces'),
('p', "**Orange.** Coller cette ligne dans Windows PowerShell, sans activer de venv. La fenêtre s'ouvre au bout de 20 à 40 secondes. Laisser le terminal ouvert tant qu'Orange est utilisé."),
('code', "C:\\mlops\\orange-env\\Scripts\\python.exe -m Orange.canvas"),
('p', "Pour ouvrir directement un workflow, ajouter son chemin. Il s'exécute seul à l'ouverture ; double-cliquer sur un widget pour voir son résultat. TP 5 puis TP 8 :"),
('code', "C:\\mlops\\orange-env\\Scripts\\python.exe -m Orange.canvas C:\\mlops\\tp-mlops\\workflows\\fraude-tp5.ows\nC:\\mlops\\orange-env\\Scripts\\python.exe -m Orange.canvas C:\\mlops\\tp-mlops\\workflows\\explication-tp8.ows"),
('p', "Si la fenêtre d'accueil s'affiche sans workflow : menu File, Open, puis choisir le fichier .ows dans C:\\mlops\\tp-mlops\\workflows."),
('p', "**KNIME.** Version 5.8.3, avec son propre espace de travail :"),
('code', "C:\\mlops\\knime58\\knime_5.8.3\\knime.exe -data C:\\mlops\\knime-workspace58"),
('table', [['Interface', 'Adresse', 'Ce qu\'il faut démarrer avant'],
           ['MLflow', 'http://127.0.0.1:5000', 'mlflow server (ci-dessus)'],
           ['H2O Flow', 'http://127.0.0.1:54321', 'java -jar, section TP 6'],
           ['Prefect', 'http://127.0.0.1:4200', 'prefect server start, section TP 7'],
           ['Node-RED', 'http://127.0.0.1:1880', 'node-red.cmd, section TP 7']]),
"""
m = "('table', [['Où', 'Contenu'],"
assert m in s and 'Lancer les interfaces' not in s
s = s.replace(m, bloc + "('h2', 'Où sont les fichiers'),\n" + m)
open(p, 'w', encoding='utf-8').write(s)
print('ok')
