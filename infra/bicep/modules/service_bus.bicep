// Service Bus module - Milestone 18
targetScope = 'resourceGroup'

@description('Service Bus namespace name')
param namespaceName string

@description('Queue name')
param queueName string = 'jira-development-tasks'

@description('Location')
param location string = resourceGroup().location
