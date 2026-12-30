"""Capture la fenetre dont le titre contient un texte donne (PrintWindow).
usage : python fenetre.py "<texte du titre>" sortie.png [largeur hauteur]"""
import sys, time, ctypes
import win32gui, win32ui, win32con
from PIL import Image

motif, sortie = sys.argv[1], sys.argv[2]
taille = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else None
trouve = []
win32gui.EnumWindows(lambda h, _: trouve.append(h) if win32gui.IsWindowVisible(h) and motif in win32gui.GetWindowText(h) else None, None)
if not trouve:
    sys.exit('fenetre introuvable : ' + motif)
h = trouve[0]
win32gui.ShowWindow(h, win32con.SW_RESTORE)
if taille:
    win32gui.MoveWindow(h, 20, 20, taille[0], taille[1], True)
time.sleep(2)
l, t, r, b = win32gui.GetWindowRect(h)
w, ht = r - l, b - t
hdc = win32gui.GetWindowDC(h); mdc = win32ui.CreateDCFromHandle(hdc); sdc = mdc.CreateCompatibleDC()
bmp = win32ui.CreateBitmap(); bmp.CreateCompatibleBitmap(mdc, w, ht); sdc.SelectObject(bmp)
ctypes.windll.user32.PrintWindow(h, sdc.GetSafeHdc(), 2)
info = bmp.GetInfo()
Image.frombuffer('RGB', (info['bmWidth'], info['bmHeight']), bmp.GetBitmapBits(True), 'raw', 'BGRX', 0, 1).save(sortie)
win32gui.DeleteObject(bmp.GetHandle()); sdc.DeleteDC(); mdc.DeleteDC(); win32gui.ReleaseDC(h, hdc)
print('capture :', win32gui.GetWindowText(h), '->', sortie, (w, ht))
