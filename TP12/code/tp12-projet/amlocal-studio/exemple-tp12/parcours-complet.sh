#!/usr/bin/env bash
# Rejoue tout le TP 12 sur la plateforme locale (vérification d'une installation).
# Prérequis : « amlocal start » tourne dans un autre terminal. Durée : 2 à 3 minutes.
set -euo pipefail
cd "$(dirname "$0")"
echo "== 1. Groupe, espace de travail, cluster"
amlocal group create -n rg-tp-mlops -l westeurope -o none
amlocal ml workspace create -n mlw-tp -g rg-tp-mlops -o none
amlocal ml compute create -n cluster-cpu --type AmlCompute --min-instances 0 --max-instances 2 \
  --size Standard_DS3_v2 -w mlw-tp -g rg-tp-mlops -o none
amlocal configure --defaults workspace=mlw-tp group=rg-tp-mlops
echo "== 2. Données et environnement"
amlocal ml data create -n transactions -v 1 --type uri_file --path data/transactions.csv -o none
amlocal ml environment create -f env.yml -o none
amlocal ml data list -o table
echo "== 4. Job d'entraînement"
amlocal ml job create -f job.yml --stream | grep -E "F1 =|Completed|Failed" || true
JOB=$(amlocal ml job list --query "[0].name" -o tsv)
echo "== 5. Registre"
amlocal ml model create -n detection-fraude --type mlflow_model \
  --path azureml://jobs/$JOB/outputs/artifacts/model -o none
amlocal ml model list -o table
echo "== 6. Point de terminaison et déploiement bleu"
amlocal ml online-endpoint create -f endpoint.yml -o none
amlocal ml online-deployment create -f deploy-bleu.yml --all-traffic -o none
echo "== 7. Appels"
amlocal ml online-endpoint invoke -n endpoint-fraude-tp -r requete.json
CLE=$(amlocal ml online-endpoint get-credentials -n endpoint-fraude-tp -o tsv --query primaryKey)
URI=$(amlocal ml online-endpoint show -n endpoint-fraude-tp --query scoring_uri -o tsv)
curl -s -X POST "$URI" -H 'Content-Type: application/json' -H "Authorization: Bearer $CLE" -d @requete.json; echo
echo "== 8. Version 2, déploiement vert, bascule 90/10 puis retour arrière"
amlocal ml job create -f job.yml --set inputs.max_depth=8 --stream | grep -E "F1 =" || true
JOB2=$(amlocal ml job list --query "[0].name" -o tsv)
amlocal ml model create -n detection-fraude --type mlflow_model \
  --path azureml://jobs/$JOB2/outputs/artifacts/model -o none
sed 's/name: bleu/name: vert/; s/detection-fraude:1/detection-fraude:2/' deploy-bleu.yml > deploy-vert.yml
amlocal ml online-deployment create -f deploy-vert.yml -o none
amlocal ml online-endpoint update -n endpoint-fraude-tp --traffic 'bleu=90 vert=10' --query traffic
amlocal ml online-endpoint update -n endpoint-fraude-tp --traffic 'bleu=100 vert=0' --query traffic
echo "== 9. Journaux et coût"
amlocal ml online-deployment get-logs -n bleu --endpoint endpoint-fraude-tp --lines 3
amlocal costs --query '{cout_total:total, par_heure:par_heure}' -o table
echo "== 10. Suppression"
amlocal ml online-endpoint delete -n endpoint-fraude-tp --yes
amlocal group delete -n rg-tp-mlops --yes
amlocal group list -o table
echo "Parcours terminé : l'installation fonctionne."
