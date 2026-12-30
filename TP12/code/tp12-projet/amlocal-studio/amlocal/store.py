"""État de la plateforme dans une base SQLite (une seule pour toute la machine)."""
import json
import sqlite3
import threading
import time

from . import config

_VERROU = threading.RLock()
_CNX = None

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (cle TEXT PRIMARY KEY, valeur TEXT);
CREATE TABLE IF NOT EXISTS groupes (nom TEXT PRIMARY KEY, region TEXT, cree REAL, etat TEXT);
CREATE TABLE IF NOT EXISTS workspaces (id INTEGER PRIMARY KEY AUTOINCREMENT, nom TEXT, groupe TEXT, region TEXT,
    cree REAL, etat TEXT, port_mlflow INTEGER, dossier TEXT, cout_id INTEGER, UNIQUE(nom, groupe));
CREATE TABLE IF NOT EXISTS calculs (ws INTEGER, nom TEXT, type TEXT, taille TEXT, min_inst INTEGER,
    max_inst INTEGER, inactivite INTEGER, cree REAL, etat TEXT, PRIMARY KEY (ws, nom));
CREATE TABLE IF NOT EXISTS noeuds (id INTEGER PRIMARY KEY AUTOINCREMENT, ws INTEGER, calcul TEXT, etat TEXT,
    depuis REAL, job TEXT, cout_id INTEGER);
CREATE TABLE IF NOT EXISTS donnees (ws INTEGER, nom TEXT, version TEXT, type TEXT, chemin TEXT, source TEXT,
    description TEXT, cree REAL, PRIMARY KEY (ws, nom, version));
CREATE TABLE IF NOT EXISTS environnements (ws INTEGER, nom TEXT, version TEXT, image TEXT, conda TEXT,
    description TEXT, cree REAL, PRIMARY KEY (ws, nom, version));
CREATE TABLE IF NOT EXISTS jobs (ws INTEGER, nom TEXT, nom_affiche TEXT, experience TEXT, statut TEXT,
    calcul TEXT, environnement TEXT, commande TEXT, entrees TEXT, run_id TEXT, cree REAL, debut REAL, fin REAL,
    erreur TEXT, execution TEXT, yaml TEXT, code TEXT, evenements TEXT, noeud INTEGER, PRIMARY KEY (ws, nom));
CREATE TABLE IF NOT EXISTS endpoints (ws INTEGER, nom TEXT UNIQUE, auth TEXT, cle1 TEXT, cle2 TEXT,
    trafic TEXT, etat TEXT, description TEXT, cree REAL, PRIMARY KEY (ws, nom));
CREATE TABLE IF NOT EXISTS deploiements (ws INTEGER, endpoint TEXT, nom TEXT, modele TEXT, taille TEXT,
    instances INTEGER, etat TEXT, cree REAL, ports TEXT, execution TEXT, erreur TEXT, cout_id INTEGER,
    PRIMARY KEY (ws, endpoint, nom));
CREATE TABLE IF NOT EXISTS requetes (ws INTEGER, endpoint TEXT, deploiement TEXT, t REAL, ms REAL, code INTEGER);
CREATE TABLE IF NOT EXISTS couts (id INTEGER PRIMARY KEY AUTOINCREMENT, groupe TEXT, workspace TEXT,
    ressource TEXT, type TEXT, taille TEXT, prix REAL, qte INTEGER, debut REAL, fin REAL);
CREATE INDEX IF NOT EXISTS idx_req ON requetes (ws, endpoint, t);
"""


def cnx():
    global _CNX
    with _VERROU:
        if _CNX is None:
            config.HOME.mkdir(parents=True, exist_ok=True)
            _CNX = sqlite3.connect(str(config.BASE), check_same_thread=False, isolation_level=None)
            _CNX.row_factory = sqlite3.Row
            _CNX.execute('PRAGMA journal_mode=WAL')
            _CNX.executescript(SCHEMA)
        return _CNX


def tous(sql, args=()):
    with _VERROU:
        return [dict(r) for r in cnx().execute(sql, args).fetchall()]


def un(sql, args=()):
    with _VERROU:
        r = cnx().execute(sql, args).fetchone()
        return dict(r) if r else None


def ex(sql, args=()):
    with _VERROU:
        cur = cnx().execute(sql, args)
        return cur.lastrowid


def maj(table, cles, **valeurs):
    """UPDATE table SET valeurs WHERE cles (dictionnaire)."""
    if not valeurs:
        return
    sets = ', '.join('%s=?' % k for k in valeurs)
    where = ' AND '.join('%s=?' % k for k in cles)
    ex('UPDATE %s SET %s WHERE %s' % (table, sets, where), list(valeurs.values()) + list(cles.values()))


def meta(cle, defaut=None):
    r = un('SELECT valeur FROM meta WHERE cle=?', (cle,))
    return json.loads(r['valeur']) if r else defaut


def set_meta(cle, valeur):
    ex('INSERT OR REPLACE INTO meta (cle, valeur) VALUES (?, ?)', (cle, json.dumps(valeur)))


def maintenant():
    return time.time()


def jl(texte, defaut=None):
    try:
        return json.loads(texte) if texte else defaut
    except ValueError:
        return defaut


def jd(obj):
    return json.dumps(obj, ensure_ascii=False)
