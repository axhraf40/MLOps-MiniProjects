"""Captures d'interfaces web avec Playwright et le navigateur Edge installe.

usage en module :
    from web import Navigateur
    with Navigateur() as nav:
        p = nav.ouvrir('http://127.0.0.1:5000')
        nav.capture(p, 'sortie.png')
"""
import sys, time
from playwright.sync_api import sync_playwright


class Navigateur:
    def __init__(self, largeur=1440, hauteur=900):
        self.l, self.h = largeur, hauteur

    def __enter__(self):
        self.pw = sync_playwright().start()
        self.b = self.pw.chromium.launch(channel='msedge', headless=True)
        self.ctx = self.b.new_context(viewport={'width': self.l, 'height': self.h},
                                      device_scale_factor=1, locale='fr-FR')
        return self

    def ouvrir(self, url, attente=3):
        p = self.ctx.new_page()
        p.goto(url, wait_until='load', timeout=60000)
        time.sleep(attente)
        return p

    def capture(self, page, sortie, pleine=False, zone=None):
        if zone is not None:
            page.locator(zone).first.screenshot(path=sortie)
        else:
            page.screenshot(path=sortie, full_page=pleine)
        print('capture web :', sortie)

    def __exit__(self, *a):
        self.ctx.close(); self.b.close(); self.pw.stop()


if __name__ == '__main__':
    with Navigateur() as nav:
        nav.capture(nav.ouvrir(sys.argv[1]), sys.argv[2])

