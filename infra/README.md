# POC infrastructure contract

`main.bicep` is a resource-group-scope, staged foundation. No subscription,
tenant, principal or operator IP is baked in. It pins Azure Verified Modules;
the MCP app is a direct resource because the pinned Container Apps AVM exposes
its secrets array as a non-secure nested-deployment parameter.
No deployment, app registration, database bootstrap, image push, secret creation,
role grant, or other Azure/Graph write is performed by this repository's preflight.

## Parameters

Supply `location`, `registryName`, `postgresName`, `postgresAvailabilityZone`,
`postgresAdminObjectId`, `postgresAdminPrincipalName`, `postgresAdminPrincipalType`,
`workspaceName`, `appInsightsName`, `environmentName`, `entraTenantId`,
`entraAudience`, `entraAllowedClientIds`, `entraAllowedUserIds`, `postgresCaPath`,
and secure `mcpCertificatePem`. All names must meet Azure naming rules and global
names must be available. The admin must be the separate, authorized Entra
bootstrap/migration authority, not an app identity. Both allowlists are comma
separated; see the API README for authorization requirements.
`postgresAvailabilityZone` is `-1` to omit the zone property, or `1`, `2`, or
`3` for an explicitly selected logical zone. The AVM module does **not** accept
`0`. Omitting the property does not guarantee non-zonal placement.

Provide `operatorIpv4` as a **secure** parameter, not in source control or a
command line. Validate it as exactly one approved public IPv4 with preflight.
ARM marks the input secure, but the address remains readable on the resulting
firewall resource by principals with resource read access. Explicitly set
`approveAzureServicesFirewall=true` only after approval: the `0.0.0.0` special
rule allows Azure-origin traffic broadly, **not just this subscription or its
Container Apps**. PG still requires Entra authentication and TLS; this is a
public network POC, not network isolation.

`appNames`, `appImages`, `appPorts`, and optional `appEnvironment` each have
three entries, ordered **web, API, MCP**. Images must be pre-pushed image
references in this registry. Environment entries are arrays of Container Apps
`{ name, value }` objects; do not put secrets in them or duplicate the
automatically supplied settings. Supply the web and MCP settings required by
their images there, including the MCP certificate thumbprint, API URL/scope,
and public URL, and the API's explicit HTTPS `CORS_ALLOWED_ORIGINS`. API gets tenant/audience/allowlists, PGHOST, PGDATABASE, PGUSER,
PGSSLROOTCERT and AZURE_CLIENT_ID automatically. `postgresCaPath` must point
to a trusted CA file actually present in the API image; the template does not
install one. The API uses `sslmode=verify-full` and PostgreSQL requires TLS.

`databaseName` defaults to `todo`. `deployApps` defaults to `false`. PG is
fixed to version 17, `Burstable/Standard_B1ms`, 32 GiB storage, auto-grow disabled, public
networking, no HA, and Entra-only auth; there is no password fallback.
The AVM explicitly manages PostgreSQL Advanced Threat Protection in the
`Disabled` state to avoid that optional paid feature; this is a security
tradeoff, not a subscription-wide Defender configuration. No region, SKU, or zone
fallback is implied. Registry is Basic with public access and admin account
disabled. Apps use separate user-assigned identities, registry-scoped AcrPull,
0.25 vCPU/0.5 GiB, a Consumption-only workload profile, and scale 0–1.
Public HTTPS ingress is enabled for all three. Log Analytics retention is 30
days; configurable `dailyQuotaGb` defaults to `0.05`. Confirm this value is
accepted in the target environment; if a minimum applies, explicitly choose an
approved supported value (for example `0.1`) instead of assuming deployment
will succeed. The daily cap is not a total cost cap and may stop useful logs.
Estimate PostgreSQL compute/storage/backups, ACR, Container Apps activity,
Log Analytics/Application Insights, networking and other services with current
prices for the selected region and expected duration; no $100 budget or final
cost is guaranteed.

## Authorized operator sequence

1. Run `scripts/preflight.py` and resolve blockers/unknowns. Verify PG 17,
   B1ms, selected zone, subscription quota/capacity, providers, account,
   admin permissions, name availability, and all Entra consent separately.
   The SKU listing alone does **not** establish deployable capacity.
2. Deploy incrementally with `deployApps=false` after explicit approval.
   Secure `mcpCertificatePem` is still a required input, even in this stage;
   the app and secret are only created when `deployApps=true`. Bootstrap and
   app image parameters must be supplied even in the first stage.
3. A separately authorized operator provisions the matching Entra certificate
   credential and supplies the PEM certificate and private key securely as
   `mcpCertificatePem`. ARM treats it as `secureString`; it is passed directly
   to the ACA secret `mcp-certificate`, mounted only in MCP at
   `/mnt/credentials/client.pem`, and is not placed in outputs or environment
   variables. Never put it in source control, ordinary parameter files, shell
   arguments, console output, or logs. Use an approved secure deployment-input
   mechanism and restrict access to the deployment and secret.
   ACA encrypts its secret store at rest, but this POC lacks a separate
   Key Vault data-plane boundary: principals allowed to list app secrets and
   code running in the app can access the PEM. Plan controlled rotation and
   revision/restart as appropriate; no automatic certificate rotation is
   configured. Removing the vault from an incremental template does not delete
   an already-created vault; the operator owns cleanup.
4. With the **separate** DB admin/migration authority and verified TLS, create
   the **API** managed identity's PostgreSQL principal, run the API's migration
   once, then grant CONNECT, schema USAGE, and SELECT/INSERT/UPDATE/DELETE on
   `tasks` and `projects`, plus SELECT/INSERT/UPDATE on `mutation_receipts`.
   Do not grant the MCP or web identities any database permissions; do
   not give the API identity schema ownership, CREATE, or migration authority.
   See `services/api/README.md`. The admin must have connectivity from the
   approved operator IP. Runtime and migration credentials are never shared.
5. Push images and configure all non-secret app settings, then redeploy
   incrementally with `deployApps=true`. Registry role propagation and the
   matching certificate registration must already work. The deployment does not itself verify app startup,
   token validation, the CA file, database grants, or end-to-end traffic.

Outputs include `appFqdns` (empty until apps are enabled), registry login
server, PostgreSQL FQDN/database, API identity client/principal ID and name,
MCP identity principal/resource ID, and Application Insights connection string.
The app list order is unchanged. Deployment permissions include narrowly
scoped resource creation and ACR role-assignment authority; bootstrap,
Entra registration/consent, and image publishing are
separate operator responsibilities. This is not a tested production topology.

## Validate

In PowerShell from the repository root, the working executable on this machine
is `%USERPROFILE%\.azure\bin\bicep.exe`; no PATH change is needed:

```powershell
& "$env:USERPROFILE\.azure\bin\bicep.exe" lint infra/main.bicep
& "$env:USERPROFILE\.azure\bin\bicep.exe" build infra/main.bicep --stdout | Out-Null
python -m unittest discover -s scripts -p 'test_*.py'
```

These commands do not deploy resources. Registry restore may need public network
access. Live deployment and cloud readiness remain unverified.
