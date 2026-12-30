"""Phase B : compare des familles d'algorithmes sur le meme decoupage, un run MLflow par algorithme."""
import sys, time, yaml, mlflow
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import GradientBoostingClassifier, HistGradientBoostingClassifier
from sklearn.svm import SVC
from sklearn.naive_bayes import GaussianNB
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import f1_score, precision_score, recall_score
from variables import charger, preparer_tableau, VARIABLES, CIBLE

P = yaml.safe_load(open('params.yaml'))
# jeu de variables : 'toutes' ou 'simples' (sans les variables par molecule, pour le defi bonus)
jeu = sys.argv[1] if len(sys.argv) > 1 else 'toutes'
cols = VARIABLES if jeu == 'toutes' else [v for v in VARIABLES if v not in ('nb_noms_dci', 'rang_prix_dci', 'ratio_prix_max_dci')]
df = preparer_tableau(charger(P['donnees']['fichier']))
X, y = df[cols], df[CIBLE]
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=P['preparation']['test_size'],
                                      random_state=P['preparation']['random_state'])
# les modeles sensibles a l'echelle recoivent un StandardScaler DANS le pipeline :
# il apprend moyenne et ecart-type sur le seul jeu d'entrainement
algos = {
    'regression_logistique': ('lineaire', make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))),
    'knn': ('plus proches voisins', make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=7))),
    'arbre_decision': ('arbre seul', DecisionTreeClassifier(max_depth=8, random_state=42)),
    'gradient_boosting': ('boosting', GradientBoostingClassifier(n_estimators=300, max_depth=4, random_state=42)),
    'hist_gradient_boosting': ('boosting', HistGradientBoostingClassifier(random_state=42)),
    'svm_rbf': ('SVM', make_pipeline(StandardScaler(), SVC(C=3, random_state=42))),
    'bayes_naif': ('bayesien naif', GaussianNB()),
    'reseau_neurones': ('reseau de neurones', make_pipeline(StandardScaler(), MLPClassifier((32, 16), max_iter=800, random_state=42))),
}
mlflow.set_tracking_uri('http://127.0.0.1:5000')
mlflow.set_experiment('medicaments-exploration')
print(f"{'algorithme':24s} {'famille':20s} {'F1':>7s} {'prec.':>7s} {'rappel':>7s} {'duree s':>8s}")
for nom, (famille, modele) in algos.items():
    with mlflow.start_run(run_name=f'{nom}-{jeu}'):
        t0 = time.perf_counter(); modele.fit(Xtr, ytr); duree = time.perf_counter() - t0
        pred = modele.predict(Xte)
        m = {'f1': f1_score(yte, pred), 'precision': precision_score(yte, pred),
             'recall': recall_score(yte, pred), 'duree_entrainement_s': duree}
        mlflow.log_params({'algorithme': nom, 'famille': famille, 'nb_variables': len(cols), 'jeu_variables': jeu})
        mlflow.log_metrics(m)
        mlflow.set_tags({'jeu_de_donnees': 'referentiel des medicaments CNOPS 2014',
                         'source': 'data.gov.ma (CNOPS), licence ODbL'})
        print(f"{nom:24s} {famille:20s} {m['f1']:7.4f} {m['precision']:7.4f} {m['recall']:7.4f} {duree:8.2f}")
