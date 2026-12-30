"""TP5 partie A : le workflow Orange construit avec les vrais widgets d'Orange 3.40.
Chaque widget est configure comme on le ferait a la souris, affiche, puis capture
(QWidget.grab). Les reglages sont ensuite ecrits dans un workflow .ows ouvrable
dans le canevas d'Orange, et le modele est sauve en .pkcls.
"""
import os, sys, time, pickle
from AnyQt.QtCore import Qt
from AnyQt.QtWidgets import QApplication
from Orange.widgets.tests.base import WidgetTest
from Orange.widgets.data.owfile import OWFile
from Orange.widgets.data.owdatasampler import OWDataSampler
from Orange.widgets.data.owtable import OWTable
from Orange.widgets.evaluate.owtestandscore import OWTestAndScore
from Orange.widgets.evaluate.owconfusionmatrix import OWConfusionMatrix
from Orange.widgets.evaluate.owrocanalysis import OWROCAnalysis
from Orange.widgets.model.owlogisticregression import OWLogisticRegression
from Orange.widgets.model.owknn import OWKNNLearner
from Orange.widgets.model.owtree import OWTreeLearner
from Orange.widgets.model.owrandomforest import OWRandomForest
from Orange.widgets.model.owgradientboosting import OWGradientBoosting
from Orange.widgets.data.owpreprocess import OWPreprocess
from Orange.widgets.model.owsavemodel import OWSaveModel

CSV = r'C:\mlops\tp-mlops\data\transactions.csv'
SHOTS = r'C:\mlops\shots'
os.makedirs(r'C:\mlops\tp-mlops\workflows', exist_ok=True)


class T(WidgetTest):
    def runTest(self):
        pass


T.setUpClass()
t = T(); t.setUp()
app = QApplication.instance()


def pause(s=1.0):
    fin = time.time() + s
    while time.time() < fin:
        app.processEvents(); time.sleep(0.05)


def capture(w, nom, larg=None, haut=None):
    w.show()
    if larg:
        w.resize(larg, haut)
    pause(1.5)
    w.grab().save(os.path.join(SHOTS, nom))
    print('capture :', nom)


# --- etape 4 : File, cible fraude en categorical -------------------------
f = t.create_widget(OWFile)
f.add_path(CSV)
f.source = f.LOCAL_FILE
f.load_data()
pause(1)
model = f.domain_editor.model()
row = [v[0] for v in model.variables].index('fraude')
model.setData(model.index(row, 1), 'categorical', Qt.EditRole)
model.setData(model.index(row, 2), 'target', Qt.EditRole)
f.apply_button.click()
pause(1)
data = t.get_output(f.Outputs.data, widget=f)
print('domaine :', data.domain, '| lignes :', len(data), '| cible :', data.domain.class_var)
capture(f, 'tp5_04_orange_file.png', 620, 700)

tab = t.create_widget(OWTable)
t.send_signal(tab.Inputs.data, data, widget=tab)
capture(tab, 'tp5_05_orange_table.png', 800, 520)

# --- etape 5 : Data Sampler 75 %, replicable, stratifie ---------------------
ds = t.create_widget(OWDataSampler)
ds.controls.sampling_type.buttons[ds.FixedProportion].click()
ds.sampleSizePercentage = 75
ds.controls.use_seed.setChecked(True)
ds.controls.stratify.setChecked(True)
t.send_signal(ds.Inputs.data, data, widget=ds)
ds.commit.now() if hasattr(ds.commit, 'now') else ds.commit()
pause(1)
train = t.get_output(ds.Outputs.data_sample, widget=ds)
test = t.get_output(ds.Outputs.remaining_data, widget=ds)
print('sampler :', len(data), '->', len(train), '|', len(test))
capture(ds, 'tp5_06_orange_sampler.png')

# --- apprenants ---------------------------------------------------------
lr = t.create_widget(OWLogisticRegression)
knn = t.create_widget(OWKNNLearner)
tree = t.create_widget(OWTreeLearner)
rf = t.create_widget(OWRandomForest)
rf.use_random_state = True; rf.n_estimators = 10; rf.apply()
gb = t.create_widget(OWGradientBoosting)
learners = {}
for w in (lr, knn, tree, rf, gb):
    pause(0.5)
    learners[w] = t.get_output(w.Outputs.learner, widget=w)

ts = t.create_widget(OWTestAndScore)
t.send_signal(ts.Inputs.train_data, train, widget=ts)
t.send_signal(ts.Inputs.test_data, test, widget=ts)
for i, (w, l) in enumerate(learners.items()):
    t.send_signal(ts.Inputs.learner, l, i, widget=ts)
ts.resampling = ts.TestOnTest
ts._param_changed()
ts.class_selection = '1'
ts._on_target_class_changed()
t.wait_until_finished(widget=ts, timeout=120000)
pause(1)


def lire_scores(nom):
    m = ts.score_table.model
    entetes = [m.headerData(j, Qt.Horizontal) for j in range(m.columnCount())]
    lignes = [[m.data(m.index(i, j)) for j in range(m.columnCount())] for i in range(m.rowCount())]
    print(nom, entetes)
    for l in lignes:
        print('   ', l)
    return entetes, lignes


avant = lire_scores('AVANT')
capture(ts, 'tp5_07_orange_testscore_avant.png', 1100, 480)

# --- etape 6 : normalisation pour kNN, 100 arbres pour la foret -------------
from Orange.preprocess import Normalize
pp = t.create_widget(OWPreprocess)
pp.set_model(pp.load({'preprocessors': [('orange.preprocess.scale', {'method': 2})]}))  # Standardize, mu=0 sigma2=1
pp.apply()
pp.commit.now() if hasattr(pp.commit, 'now') else pp.commit()
pause(1)
prep = t.get_output(pp.Outputs.preprocessor, widget=pp)
print('preprocesseur :', prep)
capture(pp, 'tp5_08_orange_preprocess.png', 800, 480)
t.send_signal(knn.Inputs.preprocessor, prep, widget=knn)
rf.n_estimators = 100; rf.apply()
pause(1)
t.send_signal(ts.Inputs.learner, t.get_output(knn.Outputs.learner, widget=knn), 1, widget=ts)
t.send_signal(ts.Inputs.learner, t.get_output(rf.Outputs.learner, widget=rf), 3, widget=ts)
t.wait_until_finished(widget=ts, timeout=120000)
pause(1)
apres = lire_scores('APRES')
capture(ts, 'tp5_09_orange_testscore_apres.png', 1100, 480)

res = t.get_output(ts.Outputs.evaluations_results, widget=ts)
cm = t.create_widget(OWConfusionMatrix)
t.send_signal(cm.Inputs.evaluation_results, res, widget=cm)
pause(1)
cm.selected_learner = [4]; cm._learner_changed()
pause(1)
capture(cm, 'tp5_10_orange_confusion.png', 820, 420)
from sklearn.metrics import confusion_matrix
import numpy as np
print('matrice GB :', confusion_matrix(res.actual, res.predicted[4]).tolist())

roc = t.create_widget(OWROCAnalysis)
t.send_signal(roc.Inputs.evaluation_results, res, widget=roc)
roc.target_index = 1; roc._on_target_changed()
pause(1)
capture(roc, 'tp5_11_orange_roc.png', 1000, 620)

# --- modele Gradient Boosting entraine sur les 75 % et sauve ---------------
t.send_signal(gb.Inputs.data, train, widget=gb)
pause(2)
modele = t.get_output(gb.Outputs.model, widget=gb)
chemin = r'C:\mlops\tp-mlops\models\fraude-gb.pkcls'
with open(chemin, 'wb') as fh:
    pickle.dump(modele, fh)
print('modele sauve :', chemin, os.path.getsize(chemin), 'octets')

# reglages de chaque widget, pour ecrire le workflow .ows
reglages = {}
for nom, w in [('File', f), ('Data Sampler', ds), ('Test and Score', ts), ('Logistic Regression', lr),
               ('kNN', knn), ('Tree', tree), ('Random Forest', rf), ('Gradient Boosting', gb),
               ('Preprocess', pp), ('Confusion Matrix', cm), ('ROC Analysis', roc), ('Data Table', tab)]:
    reglages[nom] = w.settingsHandler.pack_data(w)
pickle.dump(reglages, open(r'C:\mlops\tp-mlops\workflows\reglages.pkl', 'wb'))
print('reglages ecrits')



