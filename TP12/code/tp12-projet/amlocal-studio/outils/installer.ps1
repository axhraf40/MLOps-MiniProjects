# Installation du Studio ML local (amlocal) sous Windows.
# Lancé par 1-installer.bat. Peut se relancer sans risque : l'environnement .venv est refait à neuf.
$ErrorActionPreference = 'Continue'
$racine = Split-Path -Parent $PSScriptRoot
Set-Location $racine
[Console]::OutputEncoding = [Text.Encoding]::UTF8

function Titre($t) { Write-Host ""; Write-Host "== $t" -ForegroundColor Cyan }
function Echec($t) { Write-Host ""; Write-Host $t -ForegroundColor Red; exit 1 }

Titre "1/4  Recherche de Python 3.10 ou plus récent"
# Versions éprouvées d'abord, puis n'importe quel Python 3 récent.
$candidats = @(@('py', '-3.13'), @('py', '-3.12'), @('py', '-3.11'), @('py', '-3.10'), @('py', '-3'),
               @('python'), @('python3'))
$python = $null
foreach ($c in $candidats) {
    if (-not (Get-Command $c[0] -ErrorAction SilentlyContinue)) { continue }
    $opts = @($c | Select-Object -Skip 1)
    $v = & $c[0] @opts -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
    if ($LASTEXITCODE -ne 0 -or -not $v) { continue }
    $parties = "$v".Trim().Split('.')
    if ([int]$parties[0] -eq 3 -and [int]$parties[1] -ge 10) { $python = $c; $version = "$v".Trim(); break }
}
if (-not $python) {
    Echec @"
Python 3.10 ou plus récent est introuvable sur ce PC.
Installez-le, puis relancez 1-installer.bat :
  - depuis https://www.python.org/downloads/ (cochez « Add python.exe to PATH » pendant l'installation) ;
  - ou dans un terminal : winget install -e --id Python.Python.3.12
"@
}
Write-Host "Python $version trouvé ($($python -join ' '))."

Titre "2/4  Création de l'environnement virtuel .venv"
if (Test-Path .venv) {
    Write-Host "Un .venv existe déjà : il est remplacé."
    Remove-Item -Recurse -Force .venv -ErrorAction SilentlyContinue
    if (Test-Path .venv) {
        Echec "Impossible de supprimer .venv : fermez la fenêtre de la plateforme (2-demarrer-plateforme) et les terminaux du TP, puis relancez 1-installer.bat."
    }
}
$opts = @($python | Select-Object -Skip 1)
& $python[0] @opts -m venv .venv
$py = Join-Path $racine '.venv\Scripts\python.exe'
if ($LASTEXITCODE -ne 0 -or -not (Test-Path $py)) { Echec "La création de .venv a échoué (voir le message ci-dessus)." }

Titre "3/4  Installation des paquets (Flask, MLflow, scikit-learn, pandas...) : 3 à 10 minutes"
& $py -m pip install --disable-pip-version-check --upgrade pip
& $py -m pip install --disable-pip-version-check .
if ($LASTEXITCODE -ne 0) {
    Echec @"
L'installation des paquets a échoué (voir le message ci-dessus).
  - Vérifiez la connexion internet, puis relancez 1-installer.bat.
  - Derrière le proxy de l'établissement : avant de relancer, tapez dans un terminal
      set HTTPS_PROXY=http://adresse-du-proxy:port
"@
}

Titre "4/4  Vérification"
& (Join-Path $racine '.venv\Scripts\amlocal.exe') diagnostic
if ($LASTEXITCODE -ne 0) { Echec "Le diagnostic signale un problème : corrigez les lignes marquées ->, puis relancez 1-installer.bat." }

Write-Host ""
Write-Host "Installation terminée." -ForegroundColor Green
Write-Host "Ensuite :"
Write-Host "  1. Double-cliquez sur 2-demarrer-plateforme.bat et laissez cette fenêtre ouverte : le studio s'ouvre sur http://127.0.0.1:8800"
Write-Host "  2. Double-cliquez sur 3-terminal-tp.bat pour taper les commandes du TP 12 (amlocal à la place de az)."
