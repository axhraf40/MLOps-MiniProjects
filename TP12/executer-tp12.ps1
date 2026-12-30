# Rejoue le TP 12 sur la plateforme locale amlocal et garde les sorties pour le compte rendu.
# Usage (PowerShell) : powershell -ExecutionPolicy Bypass -File executer-tp12.ps1
# Résultat : C:\mlops\tp-mlops\tp12-projet\amlocal-studio, sorties\*.txt et captures\*.png
param(
  [string]$Cours = 'C:\Users\achra\Music\DEPLOIMENT D APP INTELLIGENTES',
  [string]$Projet = 'C:\mlops\tp-mlops\tp12-projet'
)
$ErrorActionPreference = 'Continue'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$OutputEncoding = [Text.Encoding]::UTF8
$env:PYTHONIOENCODING = 'utf-8'
$env:MLFLOW_DISABLE_TELEMETRY = 'true'
$env:DO_NOT_TRACK = '1'

$studio = Join-Path $Projet 'amlocal-studio'
$sorties = Join-Path $Projet 'sorties'
$captures = Join-Path $Projet 'captures'

# 0. Copie du zip et installation (une seule fois)
if (-not (Test-Path "$studio\.venv\Scripts\amlocal.exe")) {
  New-Item -ItemType Directory -Force $Projet | Out-Null
  Expand-Archive -Force (Join-Path $Cours 'amlocal-studio.zip') -DestinationPath $Projet
  & powershell -NoProfile -ExecutionPolicy Bypass -File "$studio\outils\installer.ps1"
  if (-not (Test-Path "$studio\.venv\Scripts\amlocal.exe")) { Write-Host 'Installation ratée' -ForegroundColor Red; exit 1 }
}
New-Item -ItemType Directory -Force $sorties, $captures | Out-Null
. "$studio\.venv\Scripts\Activate.ps1"
Set-Location "$studio\exemple-tp12"

# Plateforme : on part d'un état vide pour un parcours propre
$enMarche = $false
try { Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8800/api/sante -TimeoutSec 3 | Out-Null; $enMarche = $true } catch {}
if (-not $enMarche) {
  if (Test-Path "$env:USERPROFILE\.amlocal") { Remove-Item -Recurse -Force "$env:USERPROFILE\.amlocal" }
  Start-Process -FilePath "$studio\.venv\Scripts\amlocal.exe" -ArgumentList 'start' -WindowStyle Minimized `
    -RedirectStandardOutput "$sorties\plateforme.log" -RedirectStandardError "$sorties\plateforme-err.log"
  for ($i = 0; $i -lt 60; $i++) {
    Start-Sleep 2
    try { Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8800/ -TimeoutSec 3 | Out-Null; break } catch {}
  }
}

function Etape([string]$nom, [string[]]$commandes) {
  $f = Join-Path $sorties "$nom.txt"
  Set-Content -Encoding UTF8 $f ''
  foreach ($c in $commandes) {
    Add-Content -Encoding UTF8 $f "PS> $c"
    $r = Invoke-Expression "$c 2>&1" | Out-String -Width 200
    Add-Content -Encoding UTF8 $f $r
    Write-Host "PS> $c"; Write-Host $r
  }
}
$edge = @("${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
          "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
function Capture([string]$nom, [string]$url) {
  if (-not $edge) { return }
  $p = Join-Path $captures "$nom.png"
  # Edge headless peut rester bloqué sur une page qui se rafraîchit seule (ex. calcul avec un nœud allumé) :
  # on le lance à part et on l'arrête au bout de 45 s.
  $proc = Start-Process -FilePath $edge -PassThru -WindowStyle Hidden -ArgumentList @('--headless=new', '--disable-gpu',
     '--hide-scrollbars', '--window-size=1400,900', '--virtual-time-budget=6000',
     "--user-data-dir=$env:TEMP\edge-tp12", "--screenshot=$p", $url)
  if (-not $proc.WaitForExit(45000)) {
    & taskkill.exe /PID $proc.Id /T /F 2>$null | Out-Null
    Write-Host "Capture $nom : Edge arrêté après 45 s" -ForegroundColor Yellow
  }
  Start-Sleep 1
}
function Compter([int]$n) {
  $cle = amlocal ml online-endpoint get-credentials -n endpoint-fraude-tp -o tsv --query primaryKey
  $corps = Get-Content -Raw requete.json
  $rep = @{}
  1..$n | ForEach-Object {
    $r = Invoke-WebRequest -UseBasicParsing -Method Post -Uri http://127.0.0.1:8800/endpoints/endpoint-fraude-tp/score `
         -ContentType 'application/json' -Headers @{ Authorization = "Bearer $cle" } -Body $corps
    $d = [string]$r.Headers['azureml-model-deployment']; $rep[$d] = 1 + [int]$rep[$d]
  }
  $rep.GetEnumerator() | Sort-Object Name | ForEach-Object { '{0,-6} {1} réponses sur {2}' -f $_.Name, $_.Value, $n }
}
$W = 'http://127.0.0.1:8800/ws/rg-tp-mlops/mlw-tp'

Etape '00-installation' @('amlocal version', 'amlocal login', 'amlocal extension add -n ml -y',
  'amlocal account show --query "{abonnement:name, id:id}" -o table', 'amlocal diagnostic')
Etape '01-ressources' @('amlocal group create -n rg-tp-mlops -l westeurope -o table',
  'amlocal ml workspace create -n mlw-tp -g rg-tp-mlops --query "{nom:name, etat:provisioning_state, mlflow:mlflow_tracking_uri}"',
  'amlocal ml compute create -n cluster-cpu --type AmlCompute --min-instances 0 --max-instances 2 --size Standard_DS3_v2 -w mlw-tp -g rg-tp-mlops -o table',
  'amlocal configure --defaults workspace=mlw-tp group=rg-tp-mlops')
Etape '02-donnees-env' @('amlocal ml data create -n transactions -v 1 --type uri_file --path data/transactions.csv -o table',
  'amlocal ml environment create -f env.yml -o table', 'amlocal ml data list -o table', 'amlocal ml environment list -o table')
Etape '03-test-local' @('python src/pipeline_azure.py --data data/transactions.csv 2>$null | Select-String "F1 ="')
Remove-Item -Recurse -Force mlruns, mlflow.db -ErrorAction SilentlyContinue
Etape '04-job' @('amlocal ml job create -f job.yml --stream | Select-String -NotMatch "WARNING|UserWarning|warnings.warn"')
$job1 = amlocal ml job list --query "[0].name" -o tsv
Etape '05-registre' @('amlocal ml job list -o table',
  "amlocal ml model create -n detection-fraude --type mlflow_model --path azureml://jobs/$job1/outputs/artifacts/model -o table",
  'amlocal ml model list -o table')
Etape '06-endpoint' @('amlocal ml online-endpoint create -f endpoint.yml --query "{nom:name, auth:auth_mode, etat:provisioning_state}"',
  'amlocal ml online-deployment create -f deploy-bleu.yml --all-traffic --query "{nom:name, modele:model, etat:provisioning_state}"',
  'amlocal ml online-endpoint show -n endpoint-fraude-tp --query scoring_uri',
  'amlocal ml online-endpoint show -n endpoint-fraude-tp --query traffic')
Etape '07-appel' @('amlocal ml online-endpoint invoke -n endpoint-fraude-tp -r requete.json',
  '$CLE = amlocal ml online-endpoint get-credentials -n endpoint-fraude-tp -o tsv --query primaryKey; "cle : " + $CLE.Substring(0,6) + "... (masquée)"',
  '$URI = amlocal ml online-endpoint show -n endpoint-fraude-tp --query scoring_uri -o tsv; curl.exe -s -i -X POST $URI -H "Content-Type: application/json" -H "Authorization: Bearer $CLE" -d "@requete.json"',
  'curl.exe -s -i -X POST $URI -H "Content-Type: application/json" -H "Authorization: Bearer mauvaise-cle" -d "@requete.json"',
  'Invoke-RestMethod -Method Post -Uri $URI -ContentType "application/json" -Headers @{Authorization="Bearer $CLE"} -Body ''{"input_data":{"columns":["montant","anciennete","freq_24h","nuit"],"data":[[45.0,120,1,0]]}}'' | ConvertTo-Json -Compress')
Etape '08a-job2' @('amlocal ml job create -f job.yml --set inputs.max_depth=8 --stream | Select-String "RunId|Queued|Starting|Preparing|Running|Completed|F1 ="',
  'amlocal ml job list -o table')
$job2 = amlocal ml job list --query "[0].name" -o tsv
Etape '08b-bascule' @("amlocal ml model create -n detection-fraude --type mlflow_model --path azureml://jobs/$job2/outputs/artifacts/model -o none; amlocal ml model list -o table",
  '(Get-Content deploy-bleu.yml) -replace "name: bleu", "name: vert" -replace "detection-fraude:1", "detection-fraude:2" | Set-Content deploy-vert.yml; Get-Content deploy-vert.yml',
  'amlocal ml online-deployment create -f deploy-vert.yml --query "{nom:name, modele:model, etat:provisioning_state}"',
  'amlocal ml online-endpoint show -n endpoint-fraude-tp --query traffic',
  "amlocal ml online-endpoint update -n endpoint-fraude-tp --traffic 'bleu=90 vert=10' --query traffic",
  'Compter 200')
Capture '13-endpoint-details-90-10' "$W/endpoints/endpoint-fraude-tp"
Etape '08c-retour' @("amlocal ml online-endpoint update -n endpoint-fraude-tp --traffic 'bleu=100 vert=0' --query traffic",
  'Compter 50', 'amlocal ml online-deployment list --endpoint-name endpoint-fraude-tp -o table')
Etape '09-surveillance' @('amlocal ml online-deployment get-logs -n bleu --endpoint endpoint-fraude-tp --lines 10',
  'amlocal costs -o table')

Capture '01-accueil' 'http://127.0.0.1:8800/'
Capture '02-apercu-ws' "$W/"
Capture '03-donnees' "$W/donnees"
Capture '04-donnee-transactions' "$W/donnees/transactions"
Capture '05-environnements' "$W/environnements"
Capture '06-calcul' "$W/calcul"
Capture '07-jobs' "$W/jobs"
Capture '08-job-apercu' "$W/jobs/$job1"
Capture '09-job-metriques' "$W/jobs/$job1`?onglet=metriques"
Capture '10-job-journaux' "$W/jobs/$job1`?onglet=journaux"
Capture '11-modeles' "$W/modeles"
Capture '12-modele' "$W/modeles/detection-fraude"
Capture '14-endpoint-retour-arriere' "$W/endpoints/endpoint-fraude-tp"
Capture '15-endpoint-surveillance' "$W/endpoints/endpoint-fraude-tp`?onglet=surveillance"
Capture '16-couts' 'http://127.0.0.1:8800/couts'
Capture '17-mlflow-runs' 'http://127.0.0.1:5100/#/experiments/1/runs'

# Question 2 : un cluster qui garde un nœud allumé
Etape 'q2-min-instances' @('amlocal ml compute create -n cluster-min1 --type AmlCompute --min-instances 1 --max-instances 2 --size Standard_DS3_v2 -o table',
  'Start-Sleep 12; amlocal ml compute list -o table', 'amlocal costs -o table')
Capture '19-calcul-min1' "$W/calcul"
Capture '20-couts-min1' 'http://127.0.0.1:8800/couts'
Etape 'q2-suppression' @('amlocal ml compute delete -n cluster-min1 --yes', 'amlocal ml compute list -o table')

# Étape 10 : suppression
Etape '10-suppression' @('amlocal ml online-endpoint delete -n endpoint-fraude-tp --yes',
  'amlocal group delete -n rg-tp-mlops --yes --no-wait', 'Start-Sleep 5; amlocal group list -o table', 'amlocal costs -o table')
Capture '22-accueil-apres-suppression' 'http://127.0.0.1:8800/'
Capture '23-couts-final' 'http://127.0.0.1:8800/couts'
Remove-Item deploy-vert.yml -ErrorAction SilentlyContinue
"$job1 $job2" | Set-Content -Encoding UTF8 (Join-Path $sorties 'jobs.txt')
Write-Host "Terminé. Sorties : $sorties ; captures : $captures" -ForegroundColor Green
