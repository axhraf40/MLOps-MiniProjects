# Lance une commande longue (serveur) en arriere-plan, venv active, sortie dans un journal.
param([string]$nom, [string]$commande, [string]$dossier = 'C:\mlops\tp-mlops')
$script = @"
Set-Location '$dossier'
. .\.venv\Scripts\Activate.ps1
`$env:MLFLOW_TRACKING_URI = 'http://127.0.0.1:5000'
`$env:MLFLOW_DISABLE_AGENT_HINT = '1'
`$env:PYTHONWARNINGS = 'ignore'
$commande *> 'C:\mlops\logs\$nom.log'
"@
New-Item -ItemType Directory -Force C:\mlops\logs | Out-Null
Set-Content -Path "C:\mlops\logs\$nom.ps1" -Value $script -Encoding utf8
$p = Start-Process powershell.exe -WindowStyle Hidden -PassThru -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File',"C:\mlops\logs\$nom.ps1"
"$nom : PID $($p.Id)"
