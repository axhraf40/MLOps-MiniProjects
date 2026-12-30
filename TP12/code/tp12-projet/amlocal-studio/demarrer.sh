#!/usr/bin/env bash
# Démarre la plateforme et ouvre le studio (Linux, macOS) :  bash demarrer.sh
# Laissez ce terminal ouvert pendant la séance ; Ctrl+C pour arrêter.
cd "$(dirname "$0")" || exit 1
if [ ! -x .venv/bin/amlocal ]; then
    echo "Le Studio ML local n'est pas installé : lancez d'abord  bash installer.sh"
    exit 1
fi
export VIRTUAL_ENV="$PWD/.venv"
export PATH="$PWD/.venv/bin:$PATH"
exec amlocal start --open
