"""Captures de l'editeur Node-RED : flux 1 apres un clic, flux 2 en marche normale ou en panne."""
import sys, time
sys.path.insert(0, r'C:\mlops\tools')
from web import Navigateur
S = r'C:\mlops\shots\\'
phase = sys.argv[1]
with Navigateur(1440, 860) as nav:
    p = nav.ouvrir('http://127.0.0.1:1880/', attente=6)
    # ferme la visite guidee / les notifications eventuelles
    for t in ('Non, ne pas activer les notifications', 'No, do not enable notifications', 'Close', 'Fermer'):
        try:
            b = p.get_by_role('button', name=t)
            if b.first.is_visible(timeout=800):
                b.first.click(); time.sleep(1)
        except Exception:
            pass
    p.keyboard.press('Escape'); time.sleep(1)
    # onglet Debug de la barre laterale
    try:
        p.locator('#red-ui-tab-debug-link-button, a[href="#debug"]').first.click(); time.sleep(1)
    except Exception:
        p.keyboard.press('Control+G'); p.keyboard.press('d')
    if phase == 'flux1':
        p.get_by_text("Réentraîner d'un clic", exact=True).first.click(); time.sleep(2)
        # le petit bouton a gauche du noeud inject
        p.mouse.click(262, 141)  # le petit bouton carre a gauche du noeud inject
        time.sleep(4)
        nav.capture(p, S + 'tp7_13_nodered_flux1.png')
    elif phase in ('normal', 'panne'):
        p.get_by_text('Surveiller le modèle', exact=True).first.click(); time.sleep(32)
        nav.capture(p, S + ('tp7_14_nodered_flux2_normal.png' if phase == 'normal' else 'tp7_15_nodered_flux2_panne.png'))
