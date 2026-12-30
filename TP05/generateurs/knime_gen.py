"""Ecrit le workflow KNIME du TP5 (fichiers workflow.knime + settings.xml) sans passer par l'interface.
Reglages des noeuds : ceux de la fiche (etapes 7 a 9). Sorties : un classeur Excel par Scorer."""
import os, shutil, sys
import xml.etree.ElementTree as ET

NS = 'http://www.knime.org/2008/09/XMLConfig'
ET.register_namespace('', NS)
Q = '{%s}' % NS
EX = r'C:\mlops\knime-workspace\Example Workflows'
W = r'C:\mlops\tp-mlops\workflows\tp5-fraude'
CSV = r'C:\mlops\tp-mlops\data\transactions.csv'
OUTDIR = r'C:\mlops\tp-mlops\reports\knime'
COLS = ['montant', 'anciennete', 'freq_24h', 'nuit']


def e(parent, key, typ, val=None):
    a = {'key': key, 'type': typ, 'value': '' if val is None else str(val)}
    if val is None:
        a['isnull'] = 'true'
    return ET.SubElement(parent, Q + 'entry', a)


def c(parent, key):
    return ET.SubElement(parent, Q + 'config', {'key': key})


def find(root, key):
    for x in root.iter():
        if x.get('key') == key:
            return x


def arr(parent, key, vals):
    k = c(parent, key); e(k, 'array-size', 'xint', len(vals))
    for i, v in enumerate(vals):
        e(k, str(i), 'xstring', v)


def filtre(parent, key):
    f = c(parent, key)
    e(f, 'filter-type', 'xstring', 'STANDARD')
    arr(f, 'included_names', COLS); arr(f, 'excluded_names', ['fraude'])
    e(f, 'enforce_option', 'xstring', 'EnforceExclusion')
    p = c(f, 'name_pattern')
    e(p, 'pattern', 'xstring', ''); e(p, 'type', 'xstring', 'Wildcard')
    e(p, 'caseSensitive', 'xboolean', 'true'); e(p, 'excludeMatching', 'xboolean', 'false')
    t = c(c(f, 'datatype'), 'typelist')
    e(t, 'org.knime.core.data.IntValue', 'xboolean', 'false')
    return f


def base(factory, name, model_fn, bundle='org.knime.base', factory_settings=None):
    r = ET.Element(Q + 'config', {'key': 'settings.xml'})
    e(r, 'node_file', 'xstring', 'settings.xml')
    c(r, 'flow_stack')
    e(c(r, 'internal_node_subsettings'), 'memory_policy', 'xstring', 'CacheSmallInMemory')
    model_fn(c(r, 'model'))
    e(r, 'customDescription', 'xstring')
    e(r, 'state', 'xstring', 'IDLE')
    e(r, 'factory', 'xstring', factory)
    e(r, 'node-name', 'xstring', name)
    e(r, 'node-bundle-name', 'xstring', 'KNIME Base Nodes')
    e(r, 'node-bundle-symbolic-name', 'xstring', bundle)
    e(r, 'node-bundle-vendor', 'xstring', 'KNIME AG, Zurich, Switzerland')
    e(r, 'node-bundle-version', 'xstring', '5.8.3')
    c(r, 'factory_settings')
    e(r, 'name', 'xstring', name)
    e(r, 'hasContent', 'xboolean', 'false')
    e(r, 'isInactive', 'xboolean', 'false')
    c(r, 'ports')
    f = c(r, 'filestores'); e(f, 'file_store_location', 'xstring'); e(f, 'file_store_id', 'xstring')
    return r


def echantillon(nom):
    for d, sub, _ in os.walk(EX):
        for s in sub:
            if s.startswith(nom):
                return ET.parse(os.path.join(d, s, 'settings.xml')).getroot()


def lecteur():
    r = echantillon('CSV Reader')
    sel = find(r, 'file_selection')
    ch = find(sel, 'file_system_chooser__Internals')
    for x in ch:
        if x.get('key') == 'convenience_fs_category': x.set('value', 'LOCAL')
        if x.get('key') == 'relative_to': x.set('value', 'knime.workflow')
    p = [x for x in sel if x.get('key') == 'path'][0]
    for x in p:
        if x.get('key') == 'file_system_type': x.set('value', 'LOCAL')
        if x.get('key') == 'file_system_specifier': x.set('value', ''); x.set('isnull', 'true')
        if x.get('key') == 'path': x.set('value', CSV)
    model = find(r, 'model')
    t = find(model, 'table_spec_config_Internals')
    if t is not None:
        model.remove(t)
    for k in ('state',):
        find(r, k).set('value', 'IDLE')
    return r


def excel(chemin):
    r = echantillon('Excel Writer')
    sel = find(r, 'file_selection')
    ch = find(sel, 'file_system_chooser__Internals')
    for x in ch:
        if x.get('key') == 'convenience_fs_category': x.set('value', 'LOCAL')
    p = [x for x in sel if x.get('key') == 'path'][0]
    for x in p:
        if x.get('key') == 'file_system_type': x.set('value', 'LOCAL')
        if x.get('key') == 'file_system_specifier': x.set('value', ''); x.set('isnull', 'true')
        if x.get('key') == 'path': x.set('value', chemin)
    find(sel, 'create_missing_folders').set('value', 'true')
    find(sel, 'if_path_exists').set('value', 'overwrite')
    s = find(r, 'sheet_names')
    for x in s:
        if x.get('key') == '0': x.set('value', 'confusion')
        if x.get('key') == '1': x.set('value', 'statistiques')
    find(r, 'write_row_key').set('value', 'true')
    find(r, 'open_file_after_exec_Internals').set('value', 'false')
    find(r, 'state').set('value', 'IDLE')
    return r


def n2s():
    r = echantillon('Number To String')
    inc = find(r, 'included_names'); exc = find(r, 'excluded_names')
    for k, v in ((inc, ['fraude']), (exc, COLS)):
        for x in list(k): k.remove(x)
        e(k, 'array-size', 'xint', len(v))
        for i, s in enumerate(v): e(k, str(i), 'xstring', s)
    find(r, 'state').set('value', 'IDLE')
    return r


def partition(m):
    e(m, 'method', 'xstring', 'Relative'); e(m, 'samplingMethod', 'xstring', 'Stratified')
    e(m, 'fraction', 'xdouble', 0.75); e(m, 'count', 'xint', 100)
    e(m, 'random_seed', 'xstring', '42'); e(m, 'class_column', 'xstring', 'fraude')


def lr(m):
    e(m, 'target', 'xstring', 'fraude')
    filtre(m, 'column-filter')
    d = c(m, 'targetReferenceCategory')
    e(d, 'datacell', 'xstring', 'org.knime.core.data.def.StringCell')
    e(c(d, 'org.knime.core.data.def.StringCell'), 'StringCell', 'xstring', '0')
    e(m, 'useOrderFromTargetDomain', 'xboolean', 'false'); e(m, 'useOrderFromFeatureDomain', 'xboolean', 'false')
    e(m, 'solver', 'xstring', 'IRLS'); e(m, 'maxEpoch', 'xint', 100); e(m, 'performLazy', 'xboolean', 'false')
    e(m, 'epsilon', 'xdouble', 1e-5); e(m, 'learningRateStrategy', 'xstring', 'Fixed')
    e(m, 'prior', 'xstring', 'Uniform'); e(m, 'stepSize', 'xdouble', 0.1); e(m, 'priorVariance', 'xdouble', 0.1)
    e(m, 'inMemory', 'xboolean', 'true'); e(m, 'seed', 'xstring', '42'); e(m, 'chunkSize', 'xint', 10000)
    e(m, 'calcCoefficientStatistics', 'xboolean', 'true')


def arbres(m, modeles, profondeur, sampling, replacement, row='Random', frac=1.0):
    e(m, 'targetColumn', 'xstring', 'fraude'); e(m, 'seed', 'xstring', '42')
    e(m, 'maxLevels', 'xint', profondeur); e(m, 'minNodeSize', 'xint', -1); e(m, 'minChildSize', 'xint', -1)
    e(m, 'dataFraction', 'xdouble', frac); e(m, 'isDataSelectionWithReplacement', 'xboolean', replacement)
    e(m, 'hardCodedRootColumn', 'xstring'); e(m, 'columnSamplingMode', 'xstring', sampling)
    e(m, 'columnFractionPerTree', 'xdouble', 1.0); e(m, 'columnAbsolutePerTree', 'xint', 10)
    e(m, 'isUseDifferentAttributesAtEachNode', 'xboolean', 'true'); e(m, 'nrModels', 'xint', modeles)
    e(m, 'splitCriterion', 'xstring', 'InformationGainRatio'); e(m, 'missingValueHandling', 'xstring', 'XGBoost')
    e(m, 'useAverageSplitPoints', 'xboolean', 'true'); e(m, 'useBinaryNominalSplits', 'xboolean', 'false')
    e(m, 'fingerprintColumn', 'xstring'); filtre(m, 'columnFilterConfig')
    e(m, 'ignoreColumnsWithoutDomain', 'xboolean', 'true'); e(m, 'nrHilitePatterns', 'xint', 0)
    e(m, 'saveTargetDistributionInNodes', 'xboolean', 'false'); e(m, 'rowSamplingMode', 'xstring', row)


def rf(m):
    arbres(m, 100, -1, 'SquareRoot', 'true')


def gbt(m):
    arbres(m, 100, 4, 'None', 'false'); e(m, 'learningRate', 'xdouble', 0.1); e(m, 'alphaFraction', 'xdouble', 0.95)


def pred_arbre(m):
    e(m, 'change prediction', 'xboolean', 'false'); e(m, 'prediction column name', 'xstring', 'Prediction (fraude)')
    e(m, 'appendPredictionConfidence', 'xboolean', 'true'); e(m, 'appendClassConfidences', 'xboolean', 'true')
    e(m, 'suffixForClassProbabilities', 'xstring', ''); e(m, 'appendModelCount', 'xboolean', 'false')
    e(m, 'useSoftVoting', 'xboolean', 'false')


def pred_lr(m):
    e(m, 'has_custom_predicition_name', 'xboolean', 'false'); e(m, 'custom_prediction_name', 'xstring', 'Prediction (fraude)')
    e(m, 'include_probabilites', 'xboolean', 'false'); e(m, 'propability_columns_suffix', 'xstring', '')


def scorer(m):
    e(m, 'first', 'xstring', 'fraude'); e(m, 'second', 'xstring', 'Prediction (fraude)')
    e(m, 'flowVarPrefix', 'xstring'); e(m, 'sortingReversed', 'xboolean', 'false')
    e(m, 'sortingStrategy', 'xint', 0); e(m, 'ignore.missing.values', 'xboolean', 'true')


ENS = 'org.knime.base.node.mine.treeensemble2.node.'
SC = 'org.knime.base.node.mine.scorer.accuracy.AccuracyScorer2NodeFactory'
TE = 'org.knime.base.treeensembles2'
noeuds = {
    1: ('CSV Reader', lecteur(), (60, 200)),
    2: ('Number To String', n2s(), (200, 200)),
    3: ('Partitioning', base('org.knime.base.node.preproc.partition.PartitionNodeFactory', 'Partitioning', partition), (340, 200)),
    4: ('Logistic Regression Learner', base('org.knime.base.node.mine.regression.logistic.learner4.LogRegLearnerNodeFactory4', 'Logistic Regression Learner', lr), (500, 60)),
    5: ('Logistic Regression Predictor', base('org.knime.base.node.mine.regression.logistic.predictor.LogisticRegressionPredictorNodeFactory', 'Logistic Regression Predictor', pred_lr), (660, 80)),
    6: ('Scorer', base(SC, 'Scorer', scorer), (820, 80)),
    7: ('Random Forest Learner', base(ENS + 'randomforest.learner.classification.RandomForestClassificationLearnerNodeFactory2', 'Random Forest Learner', rf, TE), (500, 200)),
    8: ('Random Forest Predictor', base(ENS + 'randomforest.predictor.classification.RandomForestClassificationPredictorNodeFactory2', 'Random Forest Predictor', pred_arbre, TE), (660, 220)),
    9: ('Scorer', base(SC, 'Scorer', scorer), (820, 220)),
    10: ('Gradient Boosted Trees Learner', base(ENS + 'gradientboosting.learner.classification.GradientBoostingClassificationLearnerNodeFactory2', 'Gradient Boosted Trees Learner', gbt, TE), (500, 340)),
    11: ('Gradient Boosted Trees Predictor', base(ENS + 'gradientboosting.predictor.classification.GradientBoostingClassificationPredictorNodeFactory3', 'Gradient Boosted Trees Predictor', pred_arbre, TE), (660, 360)),
    12: ('Scorer', base(SC, 'Scorer', scorer), (820, 360)),
    15: ('Excel Writer', excel(OUTDIR + r'\logreg.xlsx'), (980, 80)),
    16: ('Excel Writer', excel(OUTDIR + r'\random_forest.xlsx'), (980, 220)),
    17: ('Excel Writer', excel(OUTDIR + r'\gbt.xlsx'), (980, 360)),
}
liens = [(1, 1, 2, 1), (2, 1, 3, 1),
         (3, 1, 4, 1), (4, 1, 5, 1), (3, 2, 5, 2), (5, 1, 6, 1),
         (3, 1, 7, 1), (7, 3, 8, 1), (3, 2, 8, 2), (8, 1, 9, 1),
         (3, 1, 10, 1), (10, 1, 11, 1), (3, 2, 11, 2), (11, 1, 12, 1),
         (6, 1, 15, 1), (6, 2, 15, 2), (9, 1, 16, 1), (9, 2, 16, 2), (12, 1, 17, 1), (12, 2, 17, 2)]

shutil.rmtree(W, ignore_errors=True); os.makedirs(W); os.makedirs(OUTDIR, exist_ok=True)
wf = ET.Element(Q + 'config', {'key': 'workflow.knime'})
e(wf, 'created_by', 'xstring', '5.8.3'); e(wf, 'created_by_nightly', 'xboolean', 'false')
e(wf, 'version', 'xstring', '5.1.0'); e(wf, 'name', 'xstring'); e(wf, 'customDescription', 'xstring')
e(wf, 'state', 'xstring', 'IDLE'); c(wf, 'workflow_credentials'); c(wf, 'annotations')
ns = c(wf, 'nodes')
for i, (nom, r, (x, y)) in noeuds.items():
    d = f'{nom} (#{i})'
    os.makedirs(os.path.join(W, d))
    ET.ElementTree(r).write(os.path.join(W, d, 'settings.xml'), encoding='UTF-8', xml_declaration=True)
    n = c(ns, f'node_{i}')
    e(n, 'id', 'xint', i); e(n, 'node_settings_file', 'xstring', d + '/settings.xml')
    e(n, 'node_is_meta', 'xboolean', 'false'); e(n, 'node_type', 'xstring', 'NativeNode')
    e(n, 'ui_classname', 'xstring', 'org.knime.core.node.workflow.NodeUIInformation')
    b = c(c(n, 'ui_settings'), 'extrainfo.node.bounds')
    e(b, 'array-size', 'xint', 4)
    for k, v in enumerate((x, y, 84, 93)):
        e(b, str(k), 'xint', v)
cs = c(wf, 'connections')
for k, (a, pa, b, pb) in enumerate(liens):
    l = c(cs, f'connection_{k}')
    e(l, 'sourceID', 'xint', a); e(l, 'destID', 'xint', b); e(l, 'sourcePort', 'xint', pa); e(l, 'destPort', 'xint', pb)

# --- etape 10 : composant AutoML du KNIME Hub, regle dans ses noeuds de configuration ---
SRC = r'C:\mlops\automl\x\AutoML'
CD = 'AutoML (#13)'
COMP = os.path.join(W, CD)
shutil.copytree(SRC, COMP)


def regle(dossier, fn):
    f = os.path.join(COMP, dossier, 'settings.xml')
    t = ET.parse(f); fn(t.getroot()); t.write(f, encoding='UTF-8', xml_declaration=True)


def remplace(cfg, vals):
    for x in list(cfg): cfg.remove(x)
    e(cfg, 'array-size', 'xint', len(vals))
    for i, v in enumerate(vals): e(cfg, str(i), 'xstring', v)


def cible(r):
    find(find(r, 'defaultValue'), 'column').set('value', 'fraude')
    remplace(find(r, 'possibleColumns'), ['fraude'])


def colonnes(r):
    d = find(r, 'defaultValue')
    remplace(find(d, 'columns'), COLS + ['fraude'])
    remplace(find(d, 'included_names'), COLS + ['fraude'])
    remplace(find(d, 'excluded_names'), [])


def modeles(r):
    remplace(find(find(r, 'defaultValue'), 'variable_value'),
             ['Logistic Regression', 'Decision Tree', 'Random Forest', 'Gradient Boosted Trees', 'XGBoost Trees'])


def metrique(r):
    remplace(find(find(r, 'defaultValue'), 'variable_value'), ['F-measure'])


def sans_vue(r):
    find(find(r, 'defaultValue'), 'boolean').set('value', 'false')


regle('Column Selection Configuration (#1534)', cible)
regle('Column Filter Configuration (#1523)', colonnes)
regle('Multiple Selection Configuration (#1533)', modeles)
regle('Single Selection Configuration (#1535)', metrique)
regle('Boolean Configuration (#1543)', sans_vue)

# le composant vient de KNIME 5.12 : son Table Creator (factory 3) n'existe pas en 5.8.
# ce noeud ne fait que lister 8 noms de modeles : un CSV Reader sur le meme contenu le remplace
tc = lecteur()
for x in tc.iter():
    if x.get('key') == 'path' and x.get('type') == 'xstring':
        x.set('value', r'C:\mlops\automl\all_models.csv')
find(tc, 'column_delimiter').set('value', ';')
ET.ElementTree(tc).write(os.path.join(COMP, 'Post_process (#1542)', 'Configuratio (#1333)', 'Table Creator (#1330)', 'settings.xml'),
                         encoding='UTF-8', xml_declaration=True)

# classeur du classement : Excel Writer ajoute dans le composant, derriere le Joiner (modeles + scores)
xw = excel(OUTDIR + r'\automl_classement.xlsx')
s_ = find(xw, 'sheet_names')
for x in s_:
    if x.get('key') == '0': x.set('value', 'classement')
    if x.get('key') == '1': x.set('value', 'classement2')
os.makedirs(os.path.join(COMP, 'Excel Writer (#9000)'))
ET.ElementTree(xw).write(os.path.join(COMP, 'Excel Writer (#9000)', 'settings.xml'), encoding='UTF-8', xml_declaration=True)
cf = os.path.join(COMP, 'workflow.knime')
t = ET.parse(cf); r0 = t.getroot()
nn = [x for x in r0 if x.get('key') == 'nodes'][0]
n = c(nn, 'node_9000')
e(n, 'id', 'xint', 9000); e(n, 'node_settings_file', 'xstring', 'Excel Writer (#9000)/settings.xml')
e(n, 'node_is_meta', 'xboolean', 'false'); e(n, 'node_type', 'xstring', 'NativeNode')
e(n, 'ui_classname', 'xstring', 'org.knime.core.node.workflow.NodeUIInformation')
b = c(c(n, 'ui_settings'), 'extrainfo.node.bounds'); e(b, 'array-size', 'xint', 4)
for k_, v in enumerate((1200, 700, 84, 93)): e(b, str(k_), 'xint', v)
cc = [x for x in r0 if x.get('key') == 'connections'][0]
for i_, port in enumerate((1, 2)):
    l = c(cc, f'connection_90{i_}')
    e(l, 'sourceID', 'xint', 1546); e(l, 'destID', 'xint', 9000); e(l, 'sourcePort', 'xint', 1); e(l, 'destPort', 'xint', port)
t.write(cf, encoding='UTF-8', xml_declaration=True)

n = c(ns, 'node_13')
e(n, 'id', 'xint', 13); e(n, 'node_settings_file', 'xstring', CD + '/settings.xml')
e(n, 'node_is_meta', 'xboolean', 'false'); e(n, 'node_type', 'xstring', 'SubNode')
e(n, 'ui_classname', 'xstring', 'org.knime.core.node.workflow.NodeUIInformation')
b = c(c(n, 'ui_settings'), 'extrainfo.node.bounds'); e(b, 'array-size', 'xint', 4)
for k_, v in enumerate((340, 500, 84, 93)): e(b, str(k_), 'xint', v)
l = c(cs, 'connection_13')
e(l, 'sourceID', 'xint', 2); e(l, 'destID', 'xint', 13); e(l, 'sourcePort', 'xint', 1); e(l, 'destPort', 'xint', 1)
ET.ElementTree(wf).write(os.path.join(W, 'workflow.knime'), encoding='UTF-8', xml_declaration=True)
print('workflow ecrit :', len(noeuds), 'noeuds,', len(liens), 'liens')
