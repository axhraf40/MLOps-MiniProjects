"""Liste (ou ferme) les fenetres dont le titre contient un motif.
usage : python fenetres_tp11.py <motif> [fermer]"""
import sys, win32gui, win32con, win32process
motif = sys.argv[1]
fermer = len(sys.argv) > 2
trouve = []
win32gui.EnumWindows(lambda h, _: trouve.append(h) if win32gui.IsWindowVisible(h) and motif in win32gui.GetWindowText(h) else None, None)
for h in trouve:
    print(h, win32process.GetWindowThreadProcessId(h)[1], win32gui.GetWindowText(h))
    if fermer:
        win32gui.PostMessage(h, win32con.WM_CLOSE, 0, 0)
