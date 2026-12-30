"""Ecrit le workflow Orange du TP8 (explication-tp8.ows)."""
import pickle
from orangecanvas.registry import WidgetRegistry
from orangecanvas.scheme import Scheme, SchemeNode, SchemeLink
from orangecanvas.scheme.readwrite import scheme_to_ows_stream
from orangewidget.workflow.discovery import WidgetDiscovery
from Orange.canvas.config import Config

reg = WidgetRegistry()
WidgetDiscovery(reg).run(Config.widgets_entry_points())
R = pickle.load(open(r'C:\mlops\tp-mlops\workflows\reglages_tp8.pkl', 'rb'))
E = 'orangecontrib.explain.widgets.'
qual = {'File': ('Orange.widgets.data.owfile.OWFile', (60, 200)),
        'File (2)': ('Orange.widgets.data.owfile.OWFile', (420, 480)),
        'Data Sampler': ('Orange.widgets.data.owdatasampler.OWDataSampler', (220, 200)),
        'Random Forest': ('Orange.widgets.model.owrandomforest.OWRandomForest', (420, 80)),
        'Feature Importance': (E + 'owpermutationimportance.OWPermutationImportance', (640, 40)),
        'Explain Model': (E + 'owexplainmodel.OWExplainModel', (640, 170)),
        'ICE': (E + 'owice.OWICE', (640, 300)),
        'Explain Prediction': (E + 'owexplainprediction.OWExplainPrediction', (640, 430))}
s = Scheme(title='TP8 explication', description='Dossier de Mme Benali avec les widgets Explain')
N = {}
for nom, (q, pos) in qual.items():
    N[nom] = SchemeNode(reg.widget(q), title=nom, position=pos, properties=R.get(nom, {}))
    s.add_node(N[nom])
def lien(a, o, b, i):
    s.add_link(SchemeLink(N[a], N[a].output_channel(o), N[b], N[b].input_channel(i)))
lien('File', 'Data', 'Data Sampler', 'Data')
lien('Data Sampler', 'Data Sample', 'Random Forest', 'Data')
for w in ('Feature Importance', 'Explain Model', 'ICE'):
    lien('Random Forest', 'Model', w, 'Model'); lien('Data Sampler', 'Remaining Data', w, 'Data')
lien('Random Forest', 'Model', 'Explain Prediction', 'Model')
lien('Data Sampler', 'Data Sample', 'Explain Prediction', 'Background Data')
lien('File (2)', 'Data', 'Explain Prediction', 'Data')
with open(r'C:\mlops\tp-mlops\workflows\explication-tp8.ows', 'wb') as f:
    scheme_to_ows_stream(s, f, pretty=True, pickle_fallback=True)
print('workflow ecrit :', len(s.nodes), 'widgets,', len(s.links), 'liens')
