#!/usr/bin/env bash
set -euo pipefail

ENVIRONMENT="${1:-dev}"
RESOURCE_GROUP="rg-jira-ai-developer-${ENVIRONMENT}"
LOCATION="eastus2"

echo "Deploying to environment: ${ENVIRONMENT}"
echo "Resource group: ${RESOURCE_GROUP}"
echo "Location: ${LOCATION}"

az deployment group create \
    --resource-group "${RESOURCE_GROUP}" \
    --template-file infra/bicep/main.bicep \
    --parameters infra/bicep/parameters.${ENVIRONMENT}.json \
    --name "deploy-$(date +%Y%m%d%H%M%S)"

echo "Deployment complete."
