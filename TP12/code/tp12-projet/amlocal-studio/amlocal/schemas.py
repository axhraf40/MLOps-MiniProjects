"""Validation des fichiers YAML, avec des messages comparables à ceux de la plateforme managée."""
import difflib
import re


class ErreurPlateforme(Exception):
    def __init__(self, message, code=400, details=None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or []

    def json(self):
        return {'error': {'code': self.code, 'message': self.message, 'details': self.details}}


ENT, TXT, DICO, BOOL, NUM, LISTE, TOUT = 'entier', 'texte', 'dictionnaire', 'booléen', 'nombre', 'liste', 'tout'

COMMUNS = {'$schema': TXT, 'description': TXT, 'tags': DICO}

SCHEMAS = {
    'compute': dict(COMMUNS, name=TXT, type=TXT, size=TXT, min_instances=ENT, max_instances=ENT,
                    idle_time_before_scale_down=ENT, tier=TXT, location=TXT),
    'data': dict(COMMUNS, name=TXT, version=TOUT, type=TXT, path=TXT),
    'environment': dict(COMMUNS, name=TXT, version=TOUT, image=TXT, conda_file=TOUT, build=DICO,
                        os_type=TXT),
    'job': dict(COMMUNS, type=TXT, code=TXT, command=TXT, inputs=DICO, outputs=DICO, environment=TOUT,
                compute=TXT, experiment_name=TXT, display_name=TXT, name=TXT, environment_variables=DICO,
                resources=DICO, distribution=DICO, limits=DICO, services=DICO, identity=DICO),
    'endpoint': dict(COMMUNS, name=TXT, auth_mode=TXT, traffic=DICO, mirror_traffic=DICO, location=TXT,
                     identity=DICO, public_network_access=TXT, kind=TXT),
    'deployment': dict(COMMUNS, name=TXT, endpoint_name=TXT, model=TOUT, instance_type=TXT, instance_count=ENT,
                       environment=TOUT, code_configuration=DICO, request_settings=DICO, liveness_probe=DICO,
                       readiness_probe=DICO, scale_settings=DICO, app_insights_enabled=BOOL,
                       environment_variables=DICO, egress_public_network_access=TXT, type=TXT),
}

OBLIGATOIRES = {
    'compute': ['name'], 'data': ['name', 'path'], 'environment': ['name'], 'job': ['command', 'environment'],
    'endpoint': ['name'], 'deployment': ['name', 'endpoint_name', 'model'],
}

NOMS = {  # (expression, explication)
    'groupe': (r'^[-\w.()]{1,90}$', '1 à 90 caractères : lettres, chiffres, tirets, points, parenthèses'),
    'workspace': (r'^[A-Za-z0-9][A-Za-z0-9_-]{2,32}$', '3 à 33 caractères : lettres, chiffres, - et _'),
    'compute': (r'^[A-Za-z][A-Za-z0-9-]{1,15}$', '2 à 16 caractères, commence par une lettre : lettres, '
                                                 'chiffres et tirets'),
    'endpoint': (r'^[A-Za-z][A-Za-z0-9-]{1,30}[A-Za-z0-9]$', '3 à 32 caractères, commence par une lettre, '
                                                            'lettres, chiffres et tirets'),
    'deployment': (r'^[A-Za-z][A-Za-z0-9-]{1,30}[A-Za-z0-9]$', '3 à 32 caractères, commence par une lettre'),
    'asset': (r'^[A-Za-z0-9_][A-Za-z0-9_.-]{0,254}$', 'lettres, chiffres, _, - et .'),
}


def verifier_nom(nom, genre):
    expr, expl = NOMS[genre]
    if not isinstance(nom, str) or not re.match(expr, nom):
        raise ErreurPlateforme("Nom invalide « %s » : %s." % (nom, expl))


def _type_ok(valeur, attendu):
    if attendu == TOUT:
        return True
    if attendu == ENT:
        return isinstance(valeur, int) and not isinstance(valeur, bool)
    if attendu == NUM:
        return isinstance(valeur, (int, float)) and not isinstance(valeur, bool)
    if attendu == TXT:
        return isinstance(valeur, (str, int, float)) and not isinstance(valeur, bool)
    if attendu == DICO:
        return isinstance(valeur, dict)
    if attendu == BOOL:
        return isinstance(valeur, bool)
    if attendu == LISTE:
        return isinstance(valeur, list)
    return True


def valider(doc, genre, fichier='le fichier YAML'):
    if not isinstance(doc, dict):
        raise ErreurPlateforme("%s ne contient pas une description YAML (clé: valeur)." % fichier)
    schema = SCHEMAS[genre]
    erreurs = []
    for cle, valeur in doc.items():
        if cle not in schema:
            proche = difflib.get_close_matches(str(cle), list(schema), n=1, cutoff=0.7)
            aide = ' (vouliez-vous dire « %s » ?)' % proche[0] if proche else ''
            erreurs.append({'path': cle, 'value': valeur, 'message': 'champ inconnu%s' % aide})
        elif not _type_ok(valeur, schema[cle]):
            erreurs.append({'path': cle, 'value': valeur,
                            'message': '%s attendu, reçu %r' % (schema[cle], valeur)})
    for cle in OBLIGATOIRES[genre]:
        if cle not in doc or doc[cle] in (None, ''):
            erreurs.append({'path': cle, 'value': None, 'message': 'champ obligatoire manquant'})
    if erreurs:
        lignes = ['  - %s : %s' % (e['path'], e['message']) for e in erreurs]
        raise ErreurPlateforme('La validation de %s a échoué :\n%s' % (fichier, '\n'.join(lignes)),
                               details=erreurs)
    return doc


def ref_asset(texte, prefixe_autorise=True):
    """'azureml:nom:2' -> ('nom', '2') ; 'azureml:nom@latest' -> ('nom', 'latest') ; 'nom' -> ('nom', None)."""
    t = str(texte).strip()
    if t.startswith('azureml:'):
        t = t[len('azureml:'):]
    if t.startswith('//'):
        raise ErreurPlateforme("Référence %r non prise en charge : utilisez azureml:nom:version." % texte)
    if '@' in t:
        nom, etiquette = t.split('@', 1)
        return nom, etiquette
    if ':' in t:
        nom, version = t.rsplit(':', 1)
        return nom, version
    return t, None
