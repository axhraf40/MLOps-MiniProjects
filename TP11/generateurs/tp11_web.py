"""Captures web du TP 11 (Playwright + Edge). usage : python tp11_web.py <etape>"""
import sys, time
sys.path.insert(0, r'C:\mlops\tools')
from web import Navigateur

S = 'C:/mlops/shots/tp11/'
API = 'http://localhost:8200'
FLASK = 'http://localhost:5000'
DJANGO = 'http://localhost:8280'
etape = sys.argv[1]
import os
SUF = os.environ.get('SUFFIXE', '')


def docs():
    with Navigateur(1280, 1500) as nav:
        p = nav.ouvrir(API + '/docs', 4)
        p.get_by_text('/v1/predict', exact=True).first.click(); time.sleep(2)
        nav.capture(p, S + 'tp11_07_docs.png', pleine=True)


def flask_cas(version):
    with Navigateur(900, 720) as nav:
        cas = [('benali', None), ('moins5', '-5')] + ([('abc', 'abc')] if version == 1 else [])
        for nom, montant in cas:
            p = nav.ouvrir(FLASK, 1)
            if montant is not None:
                p.fill('input[name=montant]', montant)
            p.click('button'); time.sleep(1.5)
            print(nom, '->', p.inner_text('main').split('\n')[-1])
            nav.capture(p, S + f'tp11_flask_v{version}_{nom}.png')


def django_cas(liste):
    with Navigateur(900, 760) as nav:
        for nom in liste.split(','):
            p = nav.ouvrir(DJANGO, 1)
            valeurs = {'benali': ('1800', '30', '4', True), 'moins5_nav': ('-5', '30', '4', True),
                       'moins5': ('-5', '30', '4', True), 'd250': ('250', '84', '1', False),
                       'd12000': ('12000', '2', '15', True), 'arretee': ('1800', '30', '4', True),
                       'trace': ('1800', '30', '4', True)}[nom]
            p.fill('#id_montant', valeurs[0]); p.fill('#id_anciennete', valeurs[1])
            p.fill('#id_freq_24h', valeurs[2])
            if valeurs[3]:
                p.check('#id_nuit')
            if nom == 'moins5':
                p.evaluate('document.forms[0].noValidate = true')
            p.click('button'); time.sleep(1.5)
            if nom == 'moins5_nav':
                msg = p.eval_on_selector('#id_montant', 'e => e.validationMessage')
                print(nom, '-> message du navigateur :', msg)
                # on affiche la bulle native sous forme de texte, la bulle n'etant pas capturable
                p.evaluate("m => { const d = document.createElement('div'); d.className='alerte';"
                           "d.textContent = 'Bulle du navigateur sur Montant : ' + m;"
                           "document.querySelector('main').appendChild(d); }", msg)
            else:
                print(nom, '->', p.inner_text('main').strip().split('\n')[-1])
            nav.capture(p, S + f'tp11_django_{nom}{SUF}.png')


def admin(mdp):
    with Navigateur(1440, 700) as nav:
        p = nav.ouvrir(DJANGO + '/admin/', 1)
        p.fill('#id_username', 'prof'); p.fill('#id_password', mdp)
        p.click('input[type=submit]'); time.sleep(2)
        p.goto(DJANGO + '/admin/fraude/verification/'); time.sleep(2)
        print(p.inner_text('#result_list'))
        nav.capture(p, S + f'tp11_django_admin{SUF}.png')


if etape == 'docs':
    docs()
elif etape == 'flask':
    flask_cas(int(sys.argv[2]))
elif etape == 'django':
    django_cas(sys.argv[2])
elif etape == 'admin':
    admin(sys.argv[2])

