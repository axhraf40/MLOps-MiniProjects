# Pour l'enseignant : fabrique amlocal-studio.zip, à distribuer aux étudiants, à côté du dossier du projet.
# Usage : powershell -ExecutionPolicy Bypass -File outils\creer-zip.ps1
# Le zip ne contient pas les fichiers propres à cette machine (.venv, build, caches, fichiers générés).
$ErrorActionPreference = 'Stop'
$racine = Split-Path -Parent $PSScriptRoot
$sortie = Join-Path (Split-Path -Parent $racine) 'amlocal-studio.zip'

$exclus = '^(\.venv|build|dist|\.github|\.git|\.vscode|[^/]*\.egg-info)(/|$)|(^|/)__pycache__/|\.pyc$|\.zip$|^exemple-tp12/deploy-vert\.yml$'

Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
if (Test-Path $sortie) { Remove-Item $sortie }
$zip = [IO.Compression.ZipFile]::Open($sortie, 'Create')
$n = 0
try {
    Get-ChildItem -Path $racine -Recurse -File -Force | ForEach-Object {
        $rel = $_.FullName.Substring($racine.Length + 1).Replace('\', '/')
        if ($rel -notmatch $exclus) {
            # Séparateurs « / » : le zip s'ouvre correctement sous Windows, Linux et macOS.
            [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $_.FullName, "amlocal-studio/$rel", 'Optimal')
            $n++
        }
    }
} finally { $zip.Dispose() }
Write-Host ("{0} fichiers -> {1} ({2:N1} Mo)" -f $n, $sortie, ((Get-Item $sortie).Length / 1MB)) -ForegroundColor Green
