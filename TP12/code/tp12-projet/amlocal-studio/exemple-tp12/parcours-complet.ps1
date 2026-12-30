# Rejoue tout le TP 12 sur la plateforme locale (vérification d'une installation, Windows PowerShell).
# Prérequis : « amlocal start » tourne dans une autre fenêtre. Durée : 2 à 3 minutes.
Set-Location $PSScriptRoot
function Etape($texte) { Write-Host "== $texte" -ForegroundColor Cyan }
function Verifier { if ($LASTEXITCODE -ne 0) { Write-Host "Échec : voir le message ci-dessus." -ForegroundColor Red; exit 1 } }

Etape "1. Groupe, espace de travail, cluster"
amlocal group create -n rg-tp-mlops -l westeurope -o none; Verifier
amlocal ml workspace create -n mlw-tp -g rg-tp-mlops -o none; Verifier
amlocal ml compute create -n cluster-cpu --type AmlCompute --min-instances 0 --max-instances 2 `
  --size Standard_DS3_v2 -w mlw-tp -g rg-tp-mlops -o none; Verifier
amlocal configure --defaults workspace=mlw-tp group=rg-tp-mlops; Verifier

Etape "2. Données et environnement"
amlocal ml data create -n transactions -v 1 --type uri_file --path data/transactions.csv -o none; Verifier
amlocal ml environment create -f env.yml -o none; Verifier

Etape "4. Job d'entraînement"
amlocal ml job create -f job.yml --stream | Select-String "F1 =|Completed|Failed"
$JOB = amlocal ml job list --query "[0].name" -o tsv

Etape "5. Registre"
amlocal ml model create -n detection-fraude --type mlflow_model `
  --path "azureml://jobs/$JOB/outputs/artifacts/model" -o none; Verifier
amlocal ml model list -o table

Etape "6. Point de terminaison et déploiement bleu"
amlocal ml online-endpoint create -f endpoint.yml -o none; Verifier
amlocal ml online-deployment create -f deploy-bleu.yml --all-traffic -o none; Verifier

Etape "7. Appels"
amlocal ml online-endpoint invoke -n endpoint-fraude-tp -r requete.json; Verifier
$CLE = amlocal ml online-endpoint get-credentials -n endpoint-fraude-tp -o tsv --query primaryKey
$URI = amlocal ml online-endpoint show -n endpoint-fraude-tp --query scoring_uri -o tsv
Invoke-RestMethod -Method Post -Uri $URI -ContentType "application/json" `
  -Headers @{ Authorization = "Bearer $CLE" } -InFile requete.json

Etape "8. Version 2, déploiement vert, bascule 90/10 puis retour arrière"
amlocal ml job create -f job.yml --set inputs.max_depth=8 --stream | Select-String "F1 ="
$JOB2 = amlocal ml job list --query "[0].name" -o tsv
amlocal ml model create -n detection-fraude --type mlflow_model `
  --path "azureml://jobs/$JOB2/outputs/artifacts/model" -o none; Verifier
(Get-Content deploy-bleu.yml) -replace 'name: bleu', 'name: vert' -replace 'detection-fraude:1', 'detection-fraude:2' |
  Set-Content -Encoding ascii deploy-vert.yml
amlocal ml online-deployment create -f deploy-vert.yml -o none; Verifier
amlocal ml online-endpoint update -n endpoint-fraude-tp --traffic "bleu=90 vert=10" --query traffic; Verifier
amlocal ml online-endpoint update -n endpoint-fraude-tp --traffic "bleu=100 vert=0" --query traffic; Verifier

Etape "9. Journaux et coût"
amlocal ml online-deployment get-logs -n bleu --endpoint endpoint-fraude-tp --lines 3
amlocal costs --query "{cout_total:total, par_heure:par_heure}" -o table

Etape "10. Suppression"
amlocal ml online-endpoint delete -n endpoint-fraude-tp --yes; Verifier
amlocal group delete -n rg-tp-mlops --yes; Verifier
amlocal group list -o table
Write-Host "Parcours terminé : l'installation fonctionne." -ForegroundColor Green
