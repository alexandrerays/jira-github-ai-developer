// Container Apps module - Milestone 18
targetScope = 'resourceGroup'

@description('Container Apps Environment name')
param environmentName string

@description('Location')
param location string = resourceGroup().location
