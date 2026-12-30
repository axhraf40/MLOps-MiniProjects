# Terminal du TP 12 : environnement .venv activé, dans le dossier exemple-tp12. Lancé par 3-terminal-tp.bat.
$racine = Split-Path -Parent $PSScriptRoot
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$OutputEncoding = [Text.Encoding]::UTF8
$env:PYTHONIOENCODING = 'utf-8'
if (-not (Test-Path "$racine\.venv\Scripts\Activate.ps1")) {
    Write-Host "Le Studio ML local n'est pas installé : double-cliquez d'abord sur 1-installer.bat." -ForegroundColor Red
    return
}
. "$racine\.venv\Scripts\Activate.ps1"
Set-Location "$racine\exemple-tp12"
$Host.UI.RawUI.WindowTitle = 'Terminal TP 12 (amlocal)'
Write-Host "Terminal du TP 12 prêt. Tapez les commandes du TP avec amlocal à la place de az." -ForegroundColor Green
Write-Host "La plateforme doit tourner (2-demarrer-plateforme.bat). Par exemple :"
Write-Host "  amlocal group create -n rg-tp-mlops -l westeurope"
Write-Host "Vérifier toute l'installation en 2 minutes :  .\parcours-complet.ps1"
Write-Host ""
