// Key Vault module - Milestone 18
targetScope = 'resourceGroup'

@description('Key Vault name')
param vaultName string

@description('Location')
param location string = resourceGroup().location
