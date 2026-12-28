#!/usr/bin/env bash
# À lancer dans Azure Cloud Shell (Bash). Crée des ressources payées sur le crédit étudiant.
set -euo pipefail

APP="${1:?Usage : bash azure-setup.sh NOM-UNIQUE-DE-L-APPLICATION}"
REPO="Capstone-Restoration-Team/capstone-restoration"
RG="rg-capstone"
PLAN="plan-capstone"
IDENTITY="id-capstone-github"
LOCATION="${LOCATION:-francecentral}"

az group create -n "$RG" -l "$LOCATION" -o none
az appservice plan create -g "$RG" -n "$PLAN" --is-linux --sku B1 -o none
az webapp create -g "$RG" -p "$PLAN" -n "$APP" --runtime "PYTHON:3.11" -o none
az webapp config set -g "$RG" -n "$APP" -o none \
  --startup-file "python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000"
az webapp config appsettings set -g "$RG" -n "$APP" -o none --settings \
  SCM_DO_BUILD_DURING_DEPLOYMENT=true WEBSITES_CONTAINER_START_TIME_LIMIT=600

# Sujet OIDC : les dépôts créés après le 15/07/2026 incluent les identifiants numériques.
SUBJECT=$(curl -fsSL "https://api.github.com/repos/$REPO" | python3 -c '
import json, sys
r = json.load(sys.stdin)
owner, name = r["owner"]["login"], r["name"]
if r["created_at"][:10] > "2026-07-15":
    owner += "@%d" % r["owner"]["id"]
    name += "@%d" % r["id"]
print("repo:%s/%s:ref:refs/heads/main" % (owner, name))
')

az identity create -g "$RG" -n "$IDENTITY" -o none
az identity federated-credential create -g "$RG" --identity-name "$IDENTITY" \
  --name github-main --issuer https://token.actions.githubusercontent.com \
  --subject "$SUBJECT" --audiences api://AzureADTokenExchange -o none
az role assignment create --role "Website Contributor" -o none \
  --assignee-object-id "$(az identity show -g "$RG" -n "$IDENTITY" --query principalId -o tsv)" \
  --assignee-principal-type ServicePrincipal \
  --scope "$(az webapp show -g "$RG" -n "$APP" --query id -o tsv)"

echo
echo "Sujet OIDC : $SUBJECT"
echo "--- Secrets GitHub ---"
echo "AZURE_CLIENT_ID=$(az identity show -g "$RG" -n "$IDENTITY" --query clientId -o tsv)"
echo "AZURE_TENANT_ID=$(az account show --query tenantId -o tsv)"
echo "AZURE_SUBSCRIPTION_ID=$(az account show --query id -o tsv)"
echo "--- Variables GitHub ---"
echo "AZURE_WEBAPP_NAME=$APP"
echo "AZURE_WEBAPP_URL=https://$(az webapp show -g "$RG" -n "$APP" --query defaultHostName -o tsv)"
