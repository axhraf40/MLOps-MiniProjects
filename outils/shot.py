"""Ouvre une vraie fenetre PowerShell (conhost), y execute une liste de commandes
en affichant l'invite, puis capture la fenetre en PNG.

usage : python shot.py <sortie.png> <dossier_de_travail> <commandes.txt> [colonnes] [lignes] [venv]
Le fichier de commandes contient une commande par ligne ; une ligne qui commence
par '#!' est executee sans etre affichee (preparation).
"""
import sys, os, time, subprocess, uuid, ctypes
import win32gui, win32ui, win32con
from PIL import Image

out, cwd, cmdfile = sys.argv[1], sys.argv[2], sys.argv[3]
cols = int(sys.argv[4]) if len(sys.argv) > 4 else 120
rows = int(sys.argv[5]) if len(sys.argv) > 5 else 40
venv = (sys.argv[6] if len(sys.argv) > 6 else '1') == '1'
timeout = int(os.environ.get('SHOT_TIMEOUT', '900'))

tag = uuid.uuid4().hex[:8]
marker = os.path.join(os.environ['TEMP'], f'shot_{tag}.done')
title = f'Windows PowerShell - {os.environ["USERNAME"]}@{os.environ["COMPUTERNAME"]}'
lines = open(cmdfile, encoding='utf-8-sig').read().splitlines()

ps = [
    "$ErrorActionPreference='Continue'",
    "$OutputEncoding=[Console]::OutputEncoding=[Text.Encoding]::UTF8",
    f"$host.UI.RawUI.WindowTitle='{title} {tag}'",
    "$r=$host.UI.RawUI",
    f"$r.BufferSize=New-Object Management.Automation.Host.Size({cols},9999)",
    f"$r.WindowSize=New-Object Management.Automation.Host.Size({cols},{rows})",
    f"Set-Location '{cwd}'",
    "$env:PYTHONIOENCODING='utf-8'",
    "$env:MLFLOW_DISABLE_AGENT_HINT='1'",
    "$env:PYTHONWARNINGS='ignore'",
]
if venv and os.path.exists(os.path.join(cwd, '.venv', 'Scripts', 'Activate.ps1')):
    ps.append(r". .\.venv\Scripts\Activate.ps1")
ps.append('Clear-Host')
for l in lines:
    if not l.strip():
        continue
    if l.startswith('#!'):
        ps.append(l[2:])
        continue
    esc = l.replace("'", "''")
    pre = '(.venv) ' if venv else ''
    ps.append(f"Write-Host -NoNewline '{pre}PS '; Write-Host -NoNewline (Get-Location).Path; Write-Host -NoNewline '> '; Write-Host -ForegroundColor Yellow '{esc}'")
    ps.append(f"try {{ Invoke-Expression '{esc}' }} catch {{ Write-Host -ForegroundColor Red $_ }}")
ps.append(f"Set-Content -Path '{marker}' -Value ok")
script = os.path.join(os.environ['TEMP'], f'shot_{tag}.ps1')
open(script, 'w', encoding='utf-8-sig').write('\r\n'.join(ps))

p = subprocess.Popen(['conhost.exe', 'powershell.exe', '-NoExit', '-NoProfile',
                      '-ExecutionPolicy', 'Bypass', '-File', script])
t0 = time.time()
while not os.path.exists(marker) and time.time() - t0 < timeout:
    time.sleep(0.5)
time.sleep(1.5)

hwnd = None
def cb(h, _):
    global hwnd
    import win32process
    if tag in win32gui.GetWindowText(h):
        hwnd = h
win32gui.EnumWindows(cb, None)
if not hwnd and os.environ.get('SHOT_TITRE'):
    def cb2(h, _):
        global hwnd
        if win32gui.GetClassName(h) == 'ConsoleWindowClass' and os.environ['SHOT_TITRE'] in win32gui.GetWindowText(h):
            hwnd = h
    win32gui.EnumWindows(cb2, None)
if not hwnd:
    sys.exit('fenetre introuvable')
win32gui.ShowWindow(hwnd, win32con.SW_RESTORE); time.sleep(0.8); win32gui.SetWindowText(hwnd, title); time.sleep(0.5)
l, t, r, b = win32gui.GetWindowRect(hwnd)
w, h = r - l, b - t
hdc = win32gui.GetWindowDC(hwnd)
mdc = win32ui.CreateDCFromHandle(hdc); sdc = mdc.CreateCompatibleDC()
bmp = win32ui.CreateBitmap(); bmp.CreateCompatibleBitmap(mdc, w, h)
sdc.SelectObject(bmp)
ctypes.windll.user32.PrintWindow(hwnd, sdc.GetSafeHdc(), 2)
info = bmp.GetInfo(); data = bmp.GetBitmapBits(True)
img = Image.frombuffer('RGB', (info['bmWidth'], info['bmHeight']), data, 'raw', 'BGRX', 0, 1)
# retire le titre de capture technique [tag] n'est visible que dans la barre ; on garde tel quel
img.save(out)
win32gui.DeleteObject(bmp.GetHandle()); sdc.DeleteDC(); mdc.DeleteDC(); win32gui.ReleaseDC(hwnd, hdc)
subprocess.run(['taskkill', '/PID', str(p.pid), '/T', '/F'], capture_output=True)
os.remove(marker) if os.path.exists(marker) else None
print('capture :', out, img.size, 'en', round(time.time() - t0), 's')




