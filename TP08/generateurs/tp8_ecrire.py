"""Decoupe C:\\mlops\\tp8_scripts.txt en fichiers du projet et ecrit les listes de commandes des captures."""
import re, os
t = open(r'C:\mlops\tp8_scripts.txt', encoding='utf-8').read()
for nom, corps in re.findall(r'^### (\S+)\n(.*?)(?=^### |\Z)', t, flags=re.S | re.M):
    open(os.path.join(r'C:\mlops\tp-mlops', nom), 'w', encoding='ascii', newline='\n').write(corps)
    print('ecrit', nom)
C = {'tp8_a': ['python -c "import shap, lime, interpret, fairlearn; print(\'shap\', shap.__version__, \'| fairlearn\', fairlearn.__version__)"',
               'python src/xai_importance.py', 'python src/xai_pdp.py', 'python src/xai_local.py', 'python src/xai_global.py'],
     'tp8_b': ['python src/xai_lime.py', 'python src/contrefactuel.py', 'python src/fuite.py'],
     'tp8_c': ['python src/lisibles.py'],
     'tp8_d': ['python src/ebm_monotonie.py', 'python src/equite.py']}
for k, v in C.items():
    open(rf'C:\mlops\cmds\{k}.txt', 'w', encoding='utf-8').write('\n'.join(v) + '\n')
