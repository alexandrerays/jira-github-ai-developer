targetScope = 'resourceGroup'

@description('Container Apps Environment name')
param environmentName string

@description('Location')
param location string = resourceGroup().location

@description('Log Analytics workspace ID')
param logAnalyticsId string

@description('ACR login server')
param acrLoginServer string

@description('ACR admin username')
param acrUsername string

@secure()
@description('ACR admin password')
param acrPassword string

@description('Image tag')
param imageTag string = 'latest'

// Environment variables for the apps
@secure()
@description('Service Bus connection string')
param serviceBusConnectionString string

@secure()
@description('Jira API token')
param jiraApiToken string

@secure()
@description('GitHub PAT')
param githubToken string

@secure()
@description('Foundry API key')
param foundryApiKey string

@description('Jira base URL')
param jiraBaseUrl string

@description('Jira email')
param jiraEmail string

@description('GitHub owner')
param githubOwner string

@description('GitHub repo')
param githubRepo string

@description('Foundry endpoint')
param foundryEndpoint string

@description('Foundry model deployment')
param foundryModelDeployment string

resource containerAppEnv 'Microsoft.App/managedEnvironments@2023-05-01' = {
  name: environmentName
  location: location
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: reference(logAnalyticsId, '2022-10-01').customerId
        sharedKey: listKeys(logAnalyticsId, '2022-10-01').primarySharedKey
      }
    }
  }
}

resource webhookApi 'Microsoft.App/containerApps@2023-05-01' = {
  name: 'webhook-api'
  location: location
  properties: {
    managedEnvironmentId: containerAppEnv.id
    configuration: {
      ingress: {
        external: true
        targetPort: 8000
      }
      registries: [
        {
          server: acrLoginServer
          username: acrUsername
          passwordSecretRef: 'acr-password'
        }
      ]
      secrets: [
        { name: 'acr-password', value: acrPassword }
        { name: 'sb-connection-string', value: serviceBusConnectionString }
        { name: 'jira-api-token', value: jiraApiToken }
        { name: 'github-token', value: githubToken }
        { name: 'foundry-api-key', value: foundryApiKey }
      ]
    }
    template: {
      containers: [
        {
          name: 'webhook-api'
          image: '${acrLoginServer}/webhook-api:${imageTag}'
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
          env: [
            { name: 'ENVIRONMENT', value: 'production' }
            { name: 'AZURE_SERVICE_BUS_CONNECTION_STRING', secretRef: 'sb-connection-string' }
            { name: 'AZURE_SERVICE_BUS_QUEUE', value: 'jira-development-tasks' }
            { name: 'JIRA_BASE_URL', value: jiraBaseUrl }
            { name: 'JIRA_EMAIL', value: jiraEmail }
            { name: 'JIRA_API_TOKEN', secretRef: 'jira-api-token' }
            { name: 'GITHUB_TOKEN', secretRef: 'github-token' }
            { name: 'GITHUB_OWNER', value: githubOwner }
            { name: 'GITHUB_REPO', value: githubRepo }
            { name: 'FOUNDRY_PROJECT_ENDPOINT', value: foundryEndpoint }
            { name: 'FOUNDRY_MODEL_DEPLOYMENT', value: foundryModelDeployment }
            { name: 'FOUNDRY_API_KEY', secretRef: 'foundry-api-key' }
          ]
        }
      ]
      scale: {
        minReplicas: 1
        maxReplicas: 1
      }
    }
  }
}

resource worker 'Microsoft.App/containerApps@2023-05-01' = {
  name: 'worker'
  location: location
  properties: {
    managedEnvironmentId: containerAppEnv.id
    configuration: {
      registries: [
        {
          server: acrLoginServer
          username: acrUsername
          passwordSecretRef: 'acr-password'
        }
      ]
      secrets: [
        { name: 'acr-password', value: acrPassword }
        { name: 'sb-connection-string', value: serviceBusConnectionString }
        { name: 'jira-api-token', value: jiraApiToken }
        { name: 'github-token', value: githubToken }
        { name: 'foundry-api-key', value: foundryApiKey }
      ]
    }
    template: {
      containers: [
        {
          name: 'worker'
          image: '${acrLoginServer}/worker:${imageTag}'
          resources: {
            cpu: json('1')
            memory: '2Gi'
          }
          env: [
            { name: 'ENVIRONMENT', value: 'production' }
            { name: 'AZURE_SERVICE_BUS_CONNECTION_STRING', secretRef: 'sb-connection-string' }
            { name: 'AZURE_SERVICE_BUS_QUEUE', value: 'jira-development-tasks' }
            { name: 'JIRA_BASE_URL', value: jiraBaseUrl }
            { name: 'JIRA_EMAIL', value: jiraEmail }
            { name: 'JIRA_API_TOKEN', secretRef: 'jira-api-token' }
            { name: 'GITHUB_TOKEN', secretRef: 'github-token' }
            { name: 'GITHUB_OWNER', value: githubOwner }
            { name: 'GITHUB_REPO', value: githubRepo }
            { name: 'FOUNDRY_PROJECT_ENDPOINT', value: foundryEndpoint }
            { name: 'FOUNDRY_MODEL_DEPLOYMENT', value: foundryModelDeployment }
            { name: 'FOUNDRY_API_KEY', secretRef: 'foundry-api-key' }
          ]
        }
      ]
      scale: {
        minReplicas: 1
        maxReplicas: 3
      }
    }
  }
}

output webhookApiFqdn string = webhookApi.properties.configuration.ingress.fqdn
output webhookApiUrl string = 'https://${webhookApi.properties.configuration.ingress.fqdn}'
