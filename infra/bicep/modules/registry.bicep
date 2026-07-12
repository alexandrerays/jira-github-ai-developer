// Container Registry module - Milestone 18
targetScope = 'resourceGroup'

@description('Registry name')
param registryName string

@description('Location')
param location string = resourceGroup().location
