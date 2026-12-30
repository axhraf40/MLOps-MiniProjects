"""Compteur de coût SIMULÉ. Rien n'est facturé : on calcule ce qu'aurait coûté chaque ressource.

Une ressource facturable ouvre une ligne de coût à sa création et la ferme à sa suppression.
Le compteur tourne aussi quand la plateforme est arrêtée : un point de terminaison oublié
continue de « coûter », exactement comme dans le cloud.
"""
import datetime as dt
import time

from . import config, store

LIBELLES = {'workspace': 'Espace de travail (stockage, registre, coffre de clés)',
            'noeud': 'Nœud de cluster de calcul', 'instance': 'Instance de calcul',
            'deploiement': 'Déploiement en ligne'}


def ouvrir(groupe, workspace, ressource, type_, taille, prix, qte=1, debut=None):
    return store.ex('INSERT INTO couts (groupe, workspace, ressource, type, taille, prix, qte, debut, fin) '
                    'VALUES (?,?,?,?,?,?,?,?,NULL)',
                    (groupe, workspace, ressource, type_, taille, prix, qte, debut or time.time()))


def fermer(cout_id, t=None):
    if cout_id:
        store.ex('UPDATE couts SET fin=? WHERE id=? AND fin IS NULL', (t or time.time(), cout_id))


def montant(ligne, jusqua=None):
    fin = ligne['fin'] or jusqua or time.time()
    return max(0.0, fin - ligne['debut']) / 3600.0 * ligne['prix'] * ligne['qte']


def lignes(groupe=None, workspace=None):
    sql, args = 'SELECT * FROM couts WHERE 1=1', []
    if groupe:
        sql += ' AND groupe=?'
        args.append(groupe)
    if workspace:
        sql += ' AND workspace=?'
        args.append(workspace)
    return store.tous(sql + ' ORDER BY debut', args)


def total(groupe=None, workspace=None):
    return sum(montant(l) for l in lignes(groupe, workspace))


def actives(groupe=None, workspace=None):
    return [l for l in lignes(groupe, workspace) if l['fin'] is None]


def par_heure_actif(groupe=None, workspace=None):
    return sum(l['prix'] * l['qte'] for l in actives(groupe, workspace))


def credit_restant():
    return config.CREDIT_INITIAL - total()


def par_jour(jours=14):
    """Coût par jour calendaire (heure locale) sur les derniers jours."""
    aujourd_hui = dt.date.today()
    debut_jours = [aujourd_hui - dt.timedelta(days=i) for i in range(jours - 1, -1, -1)]
    res = []
    toutes = lignes()
    for j in debut_jours:
        t0 = time.mktime(j.timetuple())
        t1 = t0 + 86400
        s = 0.0
        for l in toutes:
            a = max(l['debut'], t0)
            b = min(l['fin'] or time.time(), t1)
            if b > a:
                s += (b - a) / 3600.0 * l['prix'] * l['qte']
        res.append((j, s))
    return res


def par_ressource(groupe=None, workspace=None):
    agg = {}
    for l in lignes(groupe, workspace):
        cle = (l['groupe'], l['workspace'], l['ressource'], l['type'], l['taille'])
        a = agg.setdefault(cle, {'groupe': l['groupe'], 'workspace': l['workspace'], 'ressource': l['ressource'],
                                 'type': l['type'], 'libelle': LIBELLES.get(l['type'], l['type']),
                                 'taille': l['taille'], 'prix': l['prix'], 'heures': 0.0, 'cout': 0.0,
                                 'active': False, 'qte': 0})
        a['heures'] += max(0.0, (l['fin'] or time.time()) - l['debut']) / 3600.0 * l['qte']
        a['cout'] += montant(l)
        if l['fin'] is None:
            a['active'] = True
            a['qte'] += l['qte']
    return sorted(agg.values(), key=lambda a: -a['cout'])


def resume():
    return {'devise': 'USD (simulé)', 'credit_initial': config.CREDIT_INITIAL, 'total': round(total(), 4),
            'credit_restant': round(credit_restant(), 4), 'par_heure': round(par_heure_actif(), 4),
            'par_jour_projete': round(par_heure_actif() * 24, 4),
            'par_mois_projete': round(par_heure_actif() * 730, 2)}
