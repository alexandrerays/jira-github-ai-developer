targetScope = 'resourceGroup'

@description('Environment name')
param environment string = 'dev'

@description('Azure region')
param location string = resourceGroup().location

@description('Project name prefix')
param projectName string = 'jira-ai-dev'

// Infrastructure modules will be implemented in Milestone 18
