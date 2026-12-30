"""Réglages de la plateforme : dossiers, ports, prix simulés."""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault('MLFLOW_DISABLE_AGENT_HINT', '1')

VERSION = '1.0.0'
NOM = 'Studio ML local'

HOME = Path(os.environ.get('AMLOCAL_HOME', Path.home() / '.amlocal')).expanduser()
BASE = HOME / 'amlocal.db'
FICHIER_CONFIG = HOME / 'config.json'          # valeurs par défaut de la CLI (configure --defaults)

HOTE = '127.0.0.1'
PORT = int(os.environ.get('AMLOCAL_PORT', '8800'))
URL = os.environ.get('AMLOCAL_URL', 'http://%s:%d' % (HOTE, PORT))
PORT_MLFLOW_MIN = int(os.environ.get('AMLOCAL_PORT_MLFLOW', '5100'))
PORT_SERVICE_MIN = int(os.environ.get('AMLOCAL_PORT_SERVICE', '8900'))

# Délais simulés (secondes réelles). Sur la vraie plateforme : plusieurs minutes.
DELAI_NOEUD = float(os.environ.get('AMLOCAL_DELAI_NOEUD', '8'))        # démarrage d'un nœud de calcul
DELAI_PREPARATION = float(os.environ.get('AMLOCAL_DELAI_PREPARATION', '3'))
DELAI_WORKSPACE = float(os.environ.get('AMLOCAL_DELAI_WORKSPACE', '4'))

# Réseau d'école avec un proxy qui inspecte le HTTPS : certificat à faire confiance dans les images Docker.
CA_BUNDLE = os.environ.get('AMLOCAL_CA_BUNDLE')

WINDOWS = sys.platform.startswith('win')
LINUX = sys.platform.startswith('linux')

# Prix de catalogue (USD/h, région westeurope, Linux). DS3_v2, DS11_v2, D2as_v4, E4s_v3 et NC6s_v3 : API Azure
# Retail Prices consultée le 29/11/2026 ; DS1_v2, DS2_v2, DS4_v2 et F2s_v2 : ordres de grandeur extrapolés.
# Ici rien n'est facturé : ces prix servent seulement à calculer un coût SIMULÉ.
PRIX = {
    'Standard_DS1_v2': 0.068,
    'Standard_DS2_v2': 0.136,
    'Standard_DS3_v2': 0.272,
    'Standard_DS4_v2': 0.544,
    'Standard_DS11_v2': 0.19,
    'Standard_D2as_v4': 0.115,
    'Standard_E4s_v3': 0.32,
    'Standard_F2s_v2': 0.096,
    'Standard_NC6s_v3': 3.823,
}
PRIX_DEFAUT = 0.272
PRIX_WORKSPACE = 0.007   # stockage, registre de conteneurs, coffre de clés, journalisation (ordre de grandeur)
CREDIT_INITIAL = float(os.environ.get('AMLOCAL_CREDIT', '100'))   # comme le crédit d'un abonnement étudiant

REGIONS = ['westeurope', 'francecentral', 'northeurope', 'eastus', 'uksouth', 'germanywestcentral',
           'switzerlandnorth', 'southafricanorth', 'uaenorth']


def prix(taille):
    return PRIX.get(taille, PRIX_DEFAUT)


def lire_config():
    try:
        return json.loads(FICHIER_CONFIG.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def ecrire_config(cfg):
    HOME.mkdir(parents=True, exist_ok=True)
    FICHIER_CONFIG.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding='utf-8')
