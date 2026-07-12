targetScope = 'resourceGroup'

@description('Environment name')
param environment string = 'dev'

@description('Azure region')
param location string = resourceGroup().location

@description('Project name prefix')
param projectName string = 'jira-ai-dev'

// Secrets (passed at deploy time, not stored in parameters file)
@secure()
param serviceBusConnectionString string

@secure()
param jiraApiToken string

@secure()
param githubToken string

@secure()
param foundryApiKey string

// Non-secret config
param jiraBaseUrl string
param jiraEmail string
param githubOwner string
param githubRepo string
param foundryEndpoint string
param foundryModelDeployment string

// Resource names derived from project prefix
var registryName = replace('${projectName}${environment}acr', '-', '')
var serviceBusName = '${projectName}-${environment}-sb'
var keyVaultName = '${projectName}-${environment}-kv'
var appInsightsName = '${projectName}-${environment}-ai'
var logAnalyticsName = '${projectName}-${environment}-law'
var containerEnvName = '${projectName}-${environment}-env'
var storeName = replace('${projectName}${environment}st', '-', '')

module monitoring 'modules/monitoring.bicep' = {
  name: 'monitoring'
  params: {
    appInsightsName: appInsightsName
    workspaceName: logAnalyticsName
    location: location
  }
}

module registry 'modules/registry.bicep' = {
  name: 'registry'
  params: {
    registryName: registryName
    location: location
  }
}

module serviceBus 'modules/service_bus.bicep' = {
  name: 'serviceBus'
  params: {
    namespaceName: serviceBusName
    queueName: 'jira-development-tasks'
    location: location
  }
}

module keyVault 'modules/key_vault.bicep' = {
  name: 'keyVault'
  params: {
    vaultName: keyVaultName
    location: location
  }
}

module stateStore 'modules/state_store.bicep' = {
  name: 'stateStore'
  params: {
    storeName: storeName
    location: location
  }
}

module containerApps 'modules/container_apps.bicep' = {
  name: 'containerApps'
  params: {
    environmentName: containerEnvName
    location: location
    logAnalyticsId: monitoring.outputs.logAnalyticsId
    acrLoginServer: registry.outputs.acrLoginServer
    acrUsername: registryName
    acrPassword: listCredentials(registry.outputs.acrId, '2023-07-01').passwords[0].value
    serviceBusConnectionString: serviceBusConnectionString
    jiraApiToken: jiraApiToken
    githubToken: githubToken
    foundryApiKey: foundryApiKey
    jiraBaseUrl: jiraBaseUrl
    jiraEmail: jiraEmail
    githubOwner: githubOwner
    githubRepo: githubRepo
    foundryEndpoint: foundryEndpoint
    foundryModelDeployment: foundryModelDeployment
  }
  dependsOn: [
    monitoring
    registry
    serviceBus
  ]
}

output webhookApiUrl string = containerApps.outputs.webhookApiUrl
output acrLoginServer string = registry.outputs.acrLoginServer
