#!/usr/bin/env bash
set -euo pipefail

ENVIRONMENT="${1:-dev}"
RESOURCE_GROUP="rg-jira-ai-developer-${ENVIRONMENT}"
LOCATION="eastus2"

echo "============================================"
echo "  Jira-to-GitHub AI Developer - Deploy"
echo "  Environment: ${ENVIRONMENT}"
echo "  Resource Group: ${RESOURCE_GROUP}"
echo "============================================"

# Create resource group if it doesn't exist
echo ">> Ensuring resource group exists..."
az group create --name "${RESOURCE_GROUP}" --location "${LOCATION}" --output none

# Prompt for secrets (not stored in files)
echo ""
echo ">> Secrets (will be passed securely to Bicep):"
read -rsp "  Service Bus connection string: " SB_CONN_STR && echo ""
read -rsp "  Jira API token: " JIRA_TOKEN && echo ""
read -rsp "  GitHub PAT: " GITHUB_TOKEN && echo ""
read -rsp "  Foundry API key: " FOUNDRY_KEY && echo ""

echo ""
echo ">> Deploying infrastructure..."
az deployment group create \
    --resource-group "${RESOURCE_GROUP}" \
    --template-file infra/bicep/main.bicep \
    --parameters infra/bicep/parameters.${ENVIRONMENT}.json \
    --parameters \
        serviceBusConnectionString="${SB_CONN_STR}" \
        jiraApiToken="${JIRA_TOKEN}" \
        githubToken="${GITHUB_TOKEN}" \
        foundryApiKey="${FOUNDRY_KEY}" \
    --name "deploy-$(date +%Y%m%d%H%M%S)" \
    --output table

echo ""
echo ">> Deployment complete!"
echo ""
echo "Next steps:"
echo "  1. Push Docker images: make acr-push ACR_NAME=<registry-from-output>"
echo "  2. Update Jira webhook URL to the webhook API URL from output"
echo "  3. Verify: az containerapp logs show -n webhook-api -g ${RESOURCE_GROUP}"
