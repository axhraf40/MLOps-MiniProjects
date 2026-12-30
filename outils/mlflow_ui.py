"""Captures de l'interface MLflow.
usage : python mlflow_ui.py <sortie.png> <chemin apres #> [hauteur] [clics...]
Chaque clic est un texte visible sur lequel cliquer avant la capture.
"""
import sys, time, json
sys.path.insert(0, r'C:\mlops\tools')
from web import Navigateur

sortie, chemin = sys.argv[1], sys.argv[2]
hauteur = int(sys.argv[3]) if len(sys.argv) > 3 else 900
clics = sys.argv[4:]
with Navigateur(1440, hauteur) as nav:
    p = nav.ouvrir('http://127.0.0.1:5000/#' + chemin, attente=7)
    def fermer():
        # ferme le panneau de l'assistant s'il est ouvert
        try:
            t = p.get_by_text('MLflow Assistant', exact=True).first
            if t.is_visible(timeout=1000):
                p.mouse.click(1404, 36); time.sleep(1.5)
        except Exception:
            pass
    fermer()
    for c in clics:
        if c.startswith('wait:'):
            time.sleep(float(c[5:])); continue
        if c.startswith('css:'):
            p.locator(c[4:]).first.click(); time.sleep(2); continue
        if c.startswith('xy:'):
            x, y = map(int, c[3:].split(',')); p.mouse.click(x, y); time.sleep(2); continue
        if c.startswith('js:'):
            p.evaluate(c[3:]); time.sleep(2); continue
        p.get_by_text(c, exact=True).first.click(); time.sleep(2.5)
    time.sleep(2); fermer()
    nav.capture(p, sortie)
    from PIL import Image  # cadre la zone utile si le panneau de l'assistant est ouvert
    im = Image.open(sortie).convert('RGB')
    if im.width > 1100 and all(225 <= c <= 250 for c in im.getpixel((1068, 400))):
        im.crop((0, 0, 1066, im.height)).save(sortie)
