// Monitoring module - Milestone 18
targetScope = 'resourceGroup'

@description('Application Insights name')
param appInsightsName string

@description('Log Analytics workspace name')
param workspaceName string

@description('Location')
param location string = resourceGroup().location
