"""Lancer et arrêter des processus de façon portable (Linux, macOS, Windows)."""
import os
import shutil
import signal
import socket
import subprocess
import time
import urllib.request

from . import config


def lancer(cmd, journal, env=None, cwd=None):
    """Lance cmd (liste) en arrière-plan, sortie standard et erreurs dans le fichier journal."""
    f = open(journal, 'ab')
    opts = {}
    if config.WINDOWS:
        opts['creationflags'] = subprocess.CREATE_NEW_PROCESS_GROUP | getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    else:
        opts['start_new_session'] = True
    p = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env, cwd=cwd, **opts)
    f.close()
    return p


def vivant(pid):
    if not pid:
        return False
    if config.WINDOWS:
        r = subprocess.run(['tasklist', '/FI', 'PID eq %d' % pid], capture_output=True, text=True)
        return str(pid) in r.stdout
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    try:  # processus zombie : considéré comme mort
        with open('/proc/%d/stat' % pid) as f:
            return f.read().split()[2] != 'Z'
    except OSError:
        return True


def tuer(pid):
    """Arrête le processus et tous ses enfants."""
    if not pid:
        return
    if config.WINDOWS:
        subprocess.run(['taskkill', '/T', '/F', '/PID', str(pid)], capture_output=True)
        return
    try:
        os.killpg(os.getpgid(pid), signal.SIGTERM)
    except OSError:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            return
    for _ in range(30):
        if not vivant(pid):
            return
        time.sleep(0.1)
    try:
        os.killpg(os.getpgid(pid), signal.SIGKILL)
    except OSError:
        pass


def port_libre(debut, exclus=()):
    port = debut
    while port < debut + 2000:
        if port not in exclus:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                try:
                    s.bind(('127.0.0.1', port))
                    return port
                except OSError:
                    pass
        port += 1
    raise RuntimeError('aucun port libre à partir de %d' % debut)


def repond(url, delai=1.5):
    try:
        with urllib.request.urlopen(url, timeout=delai) as r:
            return r.status < 500
    except Exception:
        return False


def attendre(url, delai, pid=None):
    fin = time.time() + delai
    while time.time() < fin:
        if repond(url):
            return True
        if pid and not vivant(pid):
            return False
        time.sleep(0.5)
    return False


def docker_disponible():
    if not shutil.which('docker'):
        return False, "la commande docker est introuvable"
    r = subprocess.run(['docker', 'info', '--format', '{{.ServerVersion}}'], capture_output=True, text=True)
    if r.returncode != 0:
        return False, "Docker est installé mais le service ne répond pas (lancez Docker Desktop ou dockerd)"
    return True, 'Docker ' + r.stdout.strip()


def fin_du_fichier(chemin, n):
    try:
        with open(chemin, 'rb') as f:
            f.seek(0, 2)
            taille = f.tell()
            f.seek(max(0, taille - 200000))
            lignes = f.read().decode('utf-8', 'replace').splitlines()
        return lignes[-n:] if n else lignes
    except OSError:
        return []


def options_build(contexte):
    """Arguments communs de « docker build » : proxy, réseau de l'hôte (Linux), certificat d'un proxy d'école.
    Renvoie (arguments, lignes à insérer dans le Dockerfile juste après FROM)."""
    import os
    args, lignes = [], []
    for var in ('HTTP_PROXY', 'HTTPS_PROXY', 'NO_PROXY', 'http_proxy', 'https_proxy', 'no_proxy'):
        if os.environ.get(var):
            args += ['--build-arg', '%s=%s' % (var, os.environ[var])]
    if config.LINUX:
        args += ['--network', 'host']
    if config.CA_BUNDLE and os.path.isfile(config.CA_BUNDLE):
        shutil.copy(config.CA_BUNDLE, os.path.join(str(contexte), 'amlocal-ca.crt'))
        lignes = ['COPY amlocal-ca.crt /usr/local/share/amlocal-ca.crt',
                  'ENV PIP_CERT=/usr/local/share/amlocal-ca.crt REQUESTS_CA_BUNDLE=/usr/local/share/amlocal-ca.crt']
    return args, lignes
