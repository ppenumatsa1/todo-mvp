targetScope = 'resourceGroup'

@description('Azure region; must be checked for the exact requested SKU and version.')
param location string
@description('Globally unique Azure Container Registry name.')
param registryName string
@description('Globally unique PostgreSQL flexible server name.')
param postgresName string
param databaseName string = 'todo'
@description('PostgreSQL logical zone 1-3, or -1 to omit the zone; verify regional support before deployment.')
@allowed([-1, 1, 2, 3])
param postgresAvailabilityZone int
@description('Entra administrator used for database bootstrap, not the application runtime.')
param postgresAdminObjectId string
param postgresAdminPrincipalName string
@allowed(['User', 'Group', 'ServicePrincipal'])
param postgresAdminPrincipalType string
@description('Single operator IPv4 address. It will be visible to readers of the firewall resource.')
@secure()
param operatorIpv4 string
@description('Explicit approval of the broad Azure-services PostgreSQL firewall exception is required.')
@allowed([true])
param approveAzureServicesFirewall bool

param workspaceName string
@description('Log Analytics daily ingestion cap in GB; verify the accepted minimum and expected costs before deployment.')
param dailyQuotaGb string = '0.05'
param appInsightsName string
param environmentName string
@description('Three distinct app names, in web, API, MCP order.')
@minLength(3)
@maxLength(3)
param appNames array
@description('Three pre-pushed ACR image references, in web, API, MCP order.')
@minLength(3)
@maxLength(3)
param appImages array
@description('Container listening ports in web, API, MCP order.')
@minLength(3)
@maxLength(3)
param appPorts array
@description('Additional non-secret Container Apps environment-variable arrays in web, API, MCP order.')
@minLength(3)
@maxLength(3)
param appEnvironment array = [[], [], []]
@description('Deploy apps only after images, identity permissions, database bootstrap, and certificate are ready.')
param deployApps bool = false
@description('MCP client certificate and private key in PEM format. Supply securely; never use appEnvironment or outputs.')
@secure()
param mcpCertificatePem string
param entraTenantId string
param entraAudience string
@description('API allowed client IDs in the format expected by the backend.')
param entraAllowedClientIds string
@description('Comma-separated API user object IDs.')
param entraAllowedUserIds string
@description('Absolute path to a trusted PostgreSQL CA bundle supplied by the API image.')
param postgresCaPath string
param tags object = {}

module identities 'br/public:avm/res/managed-identity/user-assigned-identity:0.6.0' = [for (name, i) in appNames: {
  name: 'identity-${i}-${uniqueString(deployment().name)}'
  params: {
    name: '${name}-mi'
    location: location
    tags: tags
    enableTelemetry: false
  }
}]

module registry 'br/public:avm/res/container-registry/registry:0.13.3' = {
  name: 'registry-${uniqueString(deployment().name)}'
  params: {
    name: registryName
    location: location
    acrSku: 'Basic'
    acrAdminUserEnabled: false
    azureADAuthenticationAsArmPolicyStatus: 'enabled'
    publicNetworkAccess: 'Enabled'
    networkRuleSetDefaultAction: 'Allow'
    zoneRedundancy: 'Disabled'
    roleAssignments: [for i in range(0, 3): {
      roleDefinitionIdOrName: 'AcrPull'
      principalId: identities[i].outputs.principalId
      principalType: 'ServicePrincipal'
    }]
    tags: tags
    enableTelemetry: false
  }
}

module workspace 'br/public:avm/res/operational-insights/workspace:0.16.2' = {
  name: 'workspace-${uniqueString(deployment().name)}'
  params: {
    name: workspaceName
    location: location
    dataRetention: 30
    dailyQuotaGb: dailyQuotaGb
    forceCmkForQuery: false
    tags: tags
    enableTelemetry: false
  }
}

module insights 'br/public:avm/res/insights/component:0.8.0' = {
  name: 'insights-${uniqueString(deployment().name)}'
  params: {
    name: appInsightsName
    location: location
    workspaceResourceId: workspace.outputs.resourceId
    disableIpMasking: false
    retentionInDays: 30
    tags: tags
    enableTelemetry: false
  }
}

module environment 'br/public:avm/res/app/managed-environment:0.17.1' = {
  name: 'environment-${uniqueString(deployment().name)}'
  params: {
    name: environmentName
    location: location
    publicNetworkAccess: 'Enabled'
    zoneRedundant: false
    workloadProfiles: [{
      name: 'Consumption'
      workloadProfileType: 'Consumption'
    }]
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsWorkspaceResourceId: workspace.outputs.resourceId
    }
    tags: tags
    enableTelemetry: false
  }
}

module postgres 'br/public:avm/res/db-for-postgre-sql/flexible-server:0.16.2' = {
  name: 'postgres-${uniqueString(deployment().name)}'
  params: {
    name: postgresName
    location: location
    version: '17'
    skuName: 'Standard_B1ms'
    tier: 'Burstable'
    availabilityZone: postgresAvailabilityZone
    highAvailability: 'Disabled'
    geoRedundantBackup: 'Disabled'
    storageSizeGB: 32
    autoGrow: 'Disabled'
    // Explicitly manage the setting in Disabled state, including on redeploy.
    enableAdvancedThreatProtection: true
    serverThreatProtection: 'Disabled'
    publicNetworkAccess: 'Enabled'
    authConfig: {
      activeDirectoryAuth: 'Enabled'
      passwordAuth: 'Disabled'
      tenantId: entraTenantId
    }
    administrators: [{
      objectId: postgresAdminObjectId
      principalName: postgresAdminPrincipalName
      principalType: postgresAdminPrincipalType
      tenantId: entraTenantId
    }]
    databases: [{ name: databaseName }]
    configurations: [{ name: 'require_secure_transport', value: 'on', source: 'user-override' }]
    tags: tags
    enableTelemetry: false
  }
}

// Native child resources keep the secure IP out of AVM's non-secure nested
// firewallRules parameter. The deployed firewall resource still exposes it.
resource pgExisting 'Microsoft.DBforPostgreSQL/flexibleServers@2024-08-01' existing = {
  name: postgresName
}
resource azureFirewall 'Microsoft.DBforPostgreSQL/flexibleServers/firewallRules@2024-08-01' = if (approveAzureServicesFirewall) {
  parent: pgExisting
  name: 'AllowAzureServices'
  properties: {
    startIpAddress: '0.0.0.0'
    endIpAddress: '0.0.0.0'
  }
  dependsOn: [postgres]
}
resource operatorFirewall 'Microsoft.DBforPostgreSQL/flexibleServers/firewallRules@2024-08-01' = {
  parent: pgExisting
  name: 'Operator'
  properties: {
    startIpAddress: operatorIpv4
    endIpAddress: operatorIpv4
  }
  dependsOn: [postgres]
}

module apps 'br/public:avm/res/app/container-app:0.23.1' = [for (name, i) in take(appNames, 2): if (deployApps) {
  name: 'app-${i}-${uniqueString(deployment().name)}'
  params: {
    name: name
    location: location
    environmentResourceId: environment.outputs.resourceId
    workloadProfileName: 'Consumption'
    ingressExternal: true
    ingressAllowInsecure: false
    ingressTargetPort: appPorts[i]
    managedIdentities: {
      userAssignedResourceIds: [identities[i].outputs.resourceId]
    }
    registries: [{
      server: registry.outputs.loginServer
      identity: identities[i].outputs.resourceId
    }]
    containers: [{
      name: name
      image: appImages[i]
      resources: { cpu: json('0.25'), memory: '0.5Gi' }
      env: concat(appEnvironment[i], [
        { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: insights.outputs.connectionString }
      ], i == 1 ? [
        { name: 'ENTRA_TENANT_ID', value: entraTenantId }
        { name: 'ENTRA_AUDIENCE', value: entraAudience }
        { name: 'ENTRA_ALLOWED_CLIENT_IDS', value: entraAllowedClientIds }
        { name: 'ENTRA_ALLOWED_USER_IDS', value: entraAllowedUserIds }
        { name: 'ENTRA_REQUIRED_SCOPE', value: 'access_as_user' }
        { name: 'AZURE_CLIENT_ID', value: identities[i].outputs.clientId }
        { name: 'PGHOST', value: postgres.outputs.?fqdn ?? '' }
        { name: 'PGDATABASE', value: databaseName }
        { name: 'PGUSER', value: identities[i].outputs.name }
        { name: 'PGSSLROOTCERT', value: postgresCaPath }
      ] : [])
    }]
    scaleSettings: { minReplicas: 0, maxReplicas: 1 }
    tags: tags
    enableTelemetry: false
  }
}]

// The pinned AVM's `secrets` array is not a secure module parameter.
// Use a direct resource for MCP to avoid exposing the PEM in nested deployment history.
resource mcp 'Microsoft.App/containerApps@2026-01-01' = if (deployApps) {
  name: appNames[2]
  location: location
  tags: tags
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: { '${resourceId('Microsoft.ManagedIdentity/userAssignedIdentities', '${appNames[2]}-mi')}': {} }
  }
  properties: {
    environmentId: environment.outputs.resourceId
    workloadProfileName: 'Consumption'
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: true
        allowInsecure: false
        targetPort: appPorts[2]
        transport: 'auto'
      }
      registries: [{
        server: registry.outputs.loginServer
        identity: identities[2].outputs.resourceId
      }]
      secrets: [{
        name: 'mcp-certificate'
        value: mcpCertificatePem
      }]
    }
    template: {
      containers: [{
        name: appNames[2]
        image: appImages[2]
        resources: { cpu: json('0.25'), memory: '0.5Gi' }
        volumeMounts: [{ volumeName: 'mcp-certificate', mountPath: '/mnt/credentials' }]
        env: concat(appEnvironment[2], [
          { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: insights.outputs.connectionString }
          { name: 'ENTRA_CLIENT_CERTIFICATE_PATH', value: '/mnt/credentials/client.pem' }
        ])
      }]
      volumes: [{
        name: 'mcp-certificate'
        storageType: 'Secret'
        secrets: [{ secretRef: 'mcp-certificate', path: 'client.pem' }]
      }]
      scale: { minReplicas: 0, maxReplicas: 1 }
    }
  }
}

output appFqdns array = deployApps ? [
  apps[0]!.outputs.fqdn
  apps[1]!.outputs.fqdn
  mcp!.properties.configuration.ingress.fqdn
] : []
output registryLoginServer string = registry.outputs.loginServer
output postgresFqdn string = postgres.outputs.?fqdn ?? ''
output postgresDatabase string = databaseName
output postgresVerifiedCaPath string = postgresCaPath
output runtimeIdentityClientId string = identities[1].outputs.clientId
output runtimeIdentityPrincipalId string = identities[1].outputs.principalId
output runtimeIdentityName string = identities[1].outputs.name
output mcpIdentityPrincipalId string = identities[2].outputs.principalId
output mcpIdentityResourceId string = identities[2].outputs.resourceId
output appInsightsConnectionString string = insights.outputs.connectionString
