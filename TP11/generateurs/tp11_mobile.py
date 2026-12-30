"""Captures de l'application React Native (Expo web) en vue telephone (iPhone 13 : 390 x 844).
usage : python tp11_mobile.py <cas> [<nom_fichier>] ; cas = etats | simple | lent"""
import sys, time
sys.path.insert(0, r'C:\mlops\tools')
from web import Navigateur

S = 'C:/mlops/shots/tp11/'
URL = 'http://localhost:8281'
cas = sys.argv[1]


def ouvrir(nav):
    p = nav.ouvrir(URL, 6)
    p.wait_for_selector('text=Verifier', timeout=120000)
    p.on('console', lambda m: print('console :', m.type, m.text[:400]) if m.type in ('error', 'warning') else None)
    return p


def montant(p, v):
    champ = p.locator('input').first
    champ.fill(v)


def resultat(p):
    return p.inner_text('body').split('Verifier')[-1].strip().replace('\n', ' | ')


with Navigateur(390, 844) as nav:
    if cas == 'etats':
        p = ouvrir(nav)
        nav.capture(p, S + 'tp11_mob_1_formulaire.png')
        # etat 2 : le reseau du navigateur de test est ralenti (latence 2,5 s, emulation Chrome DevTools)
        # le temps de capturer le bouton grise ; la requete part ensuite telle quelle vers l'API.
        cdp = p.context.new_cdp_session(p)
        cdp.send('Network.enable')
        cdp.send('Network.emulateNetworkConditions', {'offline': False, 'latency': 2500,
                                                      'downloadThroughput': -1, 'uploadThroughput': -1})
        p.get_by_text('Verifier').click(); time.sleep(0.8)
        nav.capture(p, S + 'tp11_mob_2_chargement.png')
        p.wait_for_selector('text=Fraude probable', timeout=20000)
        cdp.send('Network.emulateNetworkConditions', {'offline': False, 'latency': 0,
                                                      'downloadThroughput': -1, 'uploadThroughput': -1})
        print('etat 3 ->', resultat(p))
        nav.capture(p, S + 'tp11_mob_3_resultat.png')
        montant(p, '-5'); p.get_by_text('Verifier').click(); time.sleep(2)
        print('etat 4 ->', resultat(p))
        nav.capture(p, S + 'tp11_mob_4_erreur.png')
    elif cas == 'simple':                       # un clic sur Verifier avec le dossier Benali
        p = ouvrir(nav)
        if len(sys.argv) > 3:
            montant(p, sys.argv[3])
        debut = time.time()
        p.get_by_text('Verifier').click(); time.sleep(2.5)
        print(sys.argv[2], '->', resultat(p), f'({time.time() - debut:.1f} s)')
        nav.capture(p, S + f'tp11_{sys.argv[2]}.png')
    elif cas == 'horsligne':                    # mode avion simule : navigateur mis hors ligne
        p = ouvrir(nav)
        nav.ctx.set_offline(True)
        p.get_by_text('Verifier').click(); time.sleep(2.5)
        print(sys.argv[2], '->', resultat(p))
        nav.capture(p, S + f'tp11_{sys.argv[2]}.png')
        nav.ctx.set_offline(False)
    elif cas == 'lent':                         # API muette : capture pendant l'attente puis apres
        p = ouvrir(nav)
        debut = time.time()
        p.get_by_text('Verifier').click(); time.sleep(3)
        nav.capture(p, S + f'tp11_{sys.argv[2]}_attente.png')
        p.wait_for_selector('text=Le service ne repond pas', timeout=20000)
        print(sys.argv[2], '->', resultat(p), f'({time.time() - debut:.1f} s apres le clic)')
        nav.capture(p, S + f'tp11_{sys.argv[2]}.png')
