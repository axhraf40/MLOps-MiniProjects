#!/usr/bin/env bash
# Installation du Studio ML local (amlocal) sous Linux ou macOS :  bash installer.sh
# Peut se relancer sans risque : l'environnement .venv est refait à neuf.
cd "$(dirname "$0")" || exit 1

titre() { printf '\n\033[36m== %s\033[0m\n' "$1"; }
echec() { printf '\n\033[31m%s\033[0m\n' "$1"; exit 1; }

titre "1/4  Recherche de Python 3.10 ou plus récent"
PY=""
for c in python3.13 python3.12 python3.11 python3.10 python3 python; do
    command -v "$c" >/dev/null 2>&1 || continue
    if "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then PY="$c"; break; fi
done
[ -n "$PY" ] || echec "Python 3.10 ou plus récent est introuvable. Installez-le (Ubuntu : sudo apt install python3 python3-venv ; macOS : https://www.python.org/downloads/), puis relancez bash installer.sh."
echo "Python $("$PY" -c 'import sys; print("%d.%d" % sys.version_info[:2])') trouvé ($PY)."

titre "2/4  Création de l'environnement virtuel .venv"
rm -rf .venv
"$PY" -m venv .venv && [ -x .venv/bin/python ] \
    || echec "La création de .venv a échoué. Sous Ubuntu/Debian : sudo apt install python3-venv, puis relancez bash installer.sh."

titre "3/4  Installation des paquets (Flask, MLflow, scikit-learn, pandas...) : 3 à 10 minutes"
.venv/bin/python -m pip install --disable-pip-version-check --upgrade pip
.venv/bin/python -m pip install --disable-pip-version-check . \
    || echec "L'installation des paquets a échoué (voir ci-dessus). Vérifiez la connexion internet ; derrière un proxy : export HTTPS_PROXY=http://adresse-du-proxy:port, puis relancez."

titre "4/4  Vérification"
.venv/bin/amlocal diagnostic || echec "Le diagnostic signale un problème : corrigez les lignes marquées ->, puis relancez bash installer.sh."

printf '\n\033[32mInstallation terminée.\033[0m\n'
echo "Ensuite :"
echo "  1. Terminal 1 :  bash demarrer.sh   (laissez-le ouvert : le studio s'ouvre sur http://127.0.0.1:8800)"
echo "  2. Terminal 2 :  source .venv/bin/activate && cd exemple-tp12   puis les commandes du TP 12 (amlocal à la place de az)."
