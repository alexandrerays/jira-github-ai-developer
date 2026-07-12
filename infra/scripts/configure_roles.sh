#!/usr/bin/env bash
set -euo pipefail

ENVIRONMENT="${1:-dev}"
RESOURCE_GROUP="rg-jira-ai-developer-${ENVIRONMENT}"

echo "============================================"
echo "  Configure Managed Identity Roles"
echo "  Resource Group: ${RESOURCE_GROUP}"
echo "============================================"

# Get the managed identity principal IDs from Container Apps
WEBHOOK_PRINCIPAL=$(az containerapp show \
    --name webhook-api \
    --resource-group "${RESOURCE_GROUP}" \
    --query "identity.principalId" -o tsv 2>/dev/null || echo "")

WORKER_PRINCIPAL=$(az containerapp show \
    --name worker \
    --resource-group "${RESOURCE_GROUP}" \
    --query "identity.principalId" -o tsv 2>/dev/null || echo "")

if [ -z "${WEBHOOK_PRINCIPAL}" ] || [ -z "${WORKER_PRINCIPAL}" ]; then
    echo "Error: Could not find Container App managed identities."
    echo "Make sure Container Apps are deployed with system-assigned identity enabled."
    exit 1
fi

# Service Bus Data Sender role for webhook-api
echo ">> Assigning Service Bus Data Sender to webhook-api..."
SB_NAMESPACE_ID=$(az servicebus namespace show \
    --name "jira-ai-dev-${ENVIRONMENT}-sb" \
    --resource-group "${RESOURCE_GROUP}" \
    --query id -o tsv)

az role assignment create \
    --assignee "${WEBHOOK_PRINCIPAL}" \
    --role "Azure Service Bus Data Sender" \
    --scope "${SB_NAMESPACE_ID}" \
    --output none

# Service Bus Data Receiver role for worker
echo ">> Assigning Service Bus Data Receiver to worker..."
az role assignment create \
    --assignee "${WORKER_PRINCIPAL}" \
    --role "Azure Service Bus Data Receiver" \
    --scope "${SB_NAMESPACE_ID}" \
    --output none

# Key Vault Secrets User for both
echo ">> Assigning Key Vault Secrets User..."
KV_ID=$(az keyvault show \
    --name "jira-ai-dev-${ENVIRONMENT}-kv" \
    --resource-group "${RESOURCE_GROUP}" \
    --query id -o tsv)

az role assignment create \
    --assignee "${WEBHOOK_PRINCIPAL}" \
    --role "Key Vault Secrets User" \
    --scope "${KV_ID}" \
    --output none

az role assignment create \
    --assignee "${WORKER_PRINCIPAL}" \
    --role "Key Vault Secrets User" \
    --scope "${KV_ID}" \
    --output none

echo ""
echo ">> Role assignments complete."
