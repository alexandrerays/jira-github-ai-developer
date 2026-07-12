// State Store module - Milestone 18
targetScope = 'resourceGroup'

@description('Storage account or Cosmos DB name')
param storeName string

@description('Location')
param location string = resourceGroup().location
