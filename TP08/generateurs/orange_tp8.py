"""TP8 etape 12 : widgets Explain d'Orange sur le dossier de Mme Benali.
Memes widgets et reglages que la fiche, captures par QWidget.grab, puis ecriture de explication-tp8.ows."""
import os, time, pickle
import numpy as np
from AnyQt.QtCore import Qt
from AnyQt.QtWidgets import QApplication
from Orange.widgets.tests.base import WidgetTest
from Orange.widgets.data.owfile import OWFile
from Orange.widgets.data.owdatasampler import OWDataSampler
from Orange.widgets.model.owrandomforest import OWRandomForest
from orangecontrib.explain.widgets.owexplainmodel import OWExplainModel
from orangecontrib.explain.widgets.owexplainprediction import OWExplainPrediction
from orangecontrib.explain.widgets.owice import OWICE
from orangecontrib.explain.widgets.owpermutationimportance import OWPermutationImportance

CSV = r'C:\mlops\tp-mlops\data\transactions.csv'
BEN = r'C:\mlops\tp-mlops\data\benali.csv'
SHOTS = r'C:\mlops\shots'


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


def capture(w, nom, larg, haut):
    w.show(); w.resize(larg, haut); pause(2.5)
    w.grab().save(os.path.join(SHOTS, nom)); print('capture :', nom)


def cible1(w):
    c = w._target_combo
    c.setCurrentIndex(1); c.activated[int].emit(1); pause(3)


f = t.create_widget(OWFile)
f.add_path(CSV); f.source = f.LOCAL_FILE; f.load_data(); pause(1)
model = f.domain_editor.model()
row = [v[0] for v in model.variables].index('fraude')
model.setData(model.index(row, 1), 'categorical', Qt.EditRole)
model.setData(model.index(row, 2), 'target', Qt.EditRole)
f.apply_button.click(); pause(1)
data = t.get_output(f.Outputs.data, widget=f)

ds = t.create_widget(OWDataSampler)
ds.controls.sampling_type.buttons[ds.FixedProportion].click()
ds.sampleSizePercentage = 75
ds.controls.use_seed.setChecked(True); ds.controls.stratify.setChecked(True)
t.send_signal(ds.Inputs.data, data, widget=ds)
ds.commit.now() if hasattr(ds.commit, 'now') else ds.commit()
pause(1)
train = t.get_output(ds.Outputs.data_sample, widget=ds)
reste = t.get_output(ds.Outputs.remaining_data, widget=ds)
print('sampler :', len(train), '|', len(reste))

rf = t.create_widget(OWRandomForest)
rf.use_random_state = True; rf.n_estimators = 100
t.send_signal(rf.Inputs.data, train, widget=rf); rf.apply(); pause(3)
mod = t.get_output(rf.Outputs.model, widget=rf)
print('modele :', mod)

fb = t.create_widget(OWFile)
fb.add_path(BEN); fb.source = fb.LOCAL_FILE; fb.load_data(); pause(1)
benali = t.get_output(fb.Outputs.data, widget=fb)
print('benali :', benali.domain, benali[0])

fi = t.create_widget(OWPermutationImportance)
t.send_signal(fi.Inputs.data, reste, widget=fi); t.send_signal(fi.Inputs.model, mod, widget=fi)
t.wait_until_finished(widget=fi, timeout=240000); pause(2)
res = fi.results
print('importance :', {n: round(float(np.mean(x)), 3) for n, x in zip(res.names, res.x)} if hasattr(res, 'names') else res)
print('score :', fi.score_index)
capture(fi, 'tp8_11_orange_importance.png', 900, 420)

em = t.create_widget(OWExplainModel)
t.send_signal(em.Inputs.data, reste, widget=em); t.send_signal(em.Inputs.model, mod, widget=em)
t.wait_until_finished(widget=em, timeout=240000); pause(1)
cible1(em)
capture(em, 'tp8_12_orange_explain_model.png', 1000, 520)

ice = t.create_widget(OWICE)
t.send_signal(ice.Inputs.data, reste, widget=ice); t.send_signal(ice.Inputs.model, mod, widget=ice)
t.wait_until_finished(widget=ice, timeout=240000); pause(1)
cible1(ice)
ice.feature = data.domain['montant']
ice.set_list_view_selection()
ice._OWICE__on_feature_changed()
t.wait_until_finished(widget=ice, timeout=240000); pause(2)
capture(ice, 'tp8_13_orange_ice.png', 1000, 560)

ep = t.create_widget(OWExplainPrediction)
t.send_signal(ep.Inputs.model, mod, widget=ep)
t.send_signal(ep.Inputs.background_data, train, widget=ep)
t.send_signal(ep.Inputs.data, benali, widget=ep)
t.wait_until_finished(widget=ep, timeout=240000); pause(1)
cible1(ep)
capture(ep, 'tp8_14_orange_benali.png', 1000, 720)
sc = t.get_output(ep.Outputs.scores, widget=ep)
print('prediction :', mod(benali, mod.Probs)[0])
print('contributions :', sc)
print('valeur de base :', getattr(ep, '_base_value', None), [a for a in vars(ep) if 'base' in a.lower()])

R = {}
for nom, w in [('File', f), ('File (2)', fb), ('Data Sampler', ds), ('Random Forest', rf), ('Feature Importance', fi),
               ('Explain Model', em), ('ICE', ice), ('Explain Prediction', ep)]:
    R[nom] = w.settingsHandler.pack_data(w)
pickle.dump(R, open(r'C:\mlops\tp-mlops\workflows\reglages_tp8.pkl', 'wb'))
print('reglages ecrits')
