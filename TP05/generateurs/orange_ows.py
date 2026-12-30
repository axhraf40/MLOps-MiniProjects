"""Ecrit le workflow Orange du TP5 (fraude-tp5.ows) a partir des reglages des widgets."""
import pickle, io
from orangecanvas.registry import WidgetRegistry
from orangecanvas.scheme import Scheme, SchemeNode, SchemeLink
from orangecanvas.scheme.readwrite import scheme_to_ows_stream
from orangewidget.workflow.discovery import WidgetDiscovery
from Orange.canvas.config import Config

reg = WidgetRegistry()
WidgetDiscovery(reg).run(Config.widgets_entry_points())
R = pickle.load(open(r'C:\mlops\tp-mlops\workflows\reglages.pkl', 'rb'))
R['Save Model'] = {'filename': r'C:\mlops\tp-mlops\models\fraude-gb.pkcls', 'auto_save': False}

s = Scheme(title='TP5 fraude', description='Partie A du TP5 : cinq modeles evalues sur 25 % de test')
qual = {
    'File': 'Orange.widgets.data.owfile.OWFile',
    'Data Table': 'Orange.widgets.data.owtable.OWTable',
    'Data Sampler': 'Orange.widgets.data.owdatasampler.OWDataSampler',
    'Preprocess': 'Orange.widgets.data.owpreprocess.OWPreprocess',
    'Logistic Regression': 'Orange.widgets.model.owlogisticregression.OWLogisticRegression',
    'kNN': 'Orange.widgets.model.owknn.OWKNNLearner',
    'Tree': 'Orange.widgets.model.owtree.OWTreeLearner',
    'Random Forest': 'Orange.widgets.model.owrandomforest.OWRandomForest',
    'Gradient Boosting': 'Orange.widgets.model.owgradientboosting.OWGradientBoosting',
    'Test and Score': 'Orange.widgets.evaluate.owtestandscore.OWTestAndScore',
    'Confusion Matrix': 'Orange.widgets.evaluate.owconfusionmatrix.OWConfusionMatrix',
    'ROC Analysis': 'Orange.widgets.evaluate.owrocanalysis.OWROCAnalysis',
    'Save Model': 'Orange.widgets.model.owsavemodel.OWSaveModel',
}
pos = {'File': (60, 260), 'Data Table': (200, 120), 'Data Sampler': (220, 260), 'Preprocess': (220, 420),
       'Logistic Regression': (420, 60), 'kNN': (420, 170), 'Tree': (420, 280), 'Random Forest': (420, 390),
       'Gradient Boosting': (420, 500), 'Test and Score': (640, 260), 'Confusion Matrix': (820, 170),
       'ROC Analysis': (820, 350), 'Save Model': (640, 520)}
N = {}
for nom, q in qual.items():
    N[nom] = SchemeNode(reg.widget(q), title=nom, position=pos[nom], properties=R.get(nom, {}))
    s.add_node(N[nom])


def lien(a, sortie, b, entree):
    s.add_link(SchemeLink(N[a], N[a].output_channel(sortie), N[b], N[b].input_channel(entree)))


lien('File', 'Data', 'Data Table', 'Data')
lien('File', 'Data', 'Data Sampler', 'Data')
lien('Data Sampler', 'Data Sample', 'Test and Score', 'Data')
lien('Data Sampler', 'Remaining Data', 'Test and Score', 'Test Data')
for l in ('Logistic Regression', 'kNN', 'Tree', 'Random Forest', 'Gradient Boosting'):
    lien(l, 'Learner', 'Test and Score', 'Learner')
lien('Preprocess', 'Preprocessor', 'kNN', 'Preprocessor')
lien('Test and Score', 'Evaluation Results', 'Confusion Matrix', 'Evaluation Results')
lien('Test and Score', 'Evaluation Results', 'ROC Analysis', 'Evaluation Results')
lien('Data Sampler', 'Data Sample', 'Gradient Boosting', 'Data')
lien('Gradient Boosting', 'Model', 'Save Model', 'Model')
with open(r'C:\mlops\tp-mlops\workflows\fraude-tp5.ows', 'wb') as f:
    scheme_to_ows_stream(s, f, pretty=True, pickle_fallback=True)
print('workflow ecrit :', len(s.nodes), 'widgets,', len(s.links), 'liens')
