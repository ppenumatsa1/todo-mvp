# Read-only preflight

Set these process environment variables privately:

- `PREFLIGHT_OPERATOR_IPV4`: approved single public IPv4.
- `PREFLIGHT_SUBSCRIPTION`: intended subscription ID or name.
- `PREFLIGHT_EXPECTED_TENANT_ID`: intended tenant UUID.
- `PREFLIGHT_EXPECTED_PRINCIPAL_ID`: intended signed-in user's object UUID.

Then run:

```
python scripts/preflight.py --location <exact-region> --aca-planned-environments 1
```

`--subscription`, `--tenant-id`, and `--principal-id` can override the
environment values, but command-line arguments may be visible to local process
readers. The Azure CLI subprocess also receives subscription and resource names
in its arguments; environment variables avoid placing them on the parent
command line, not all local process visibility. Optional `--resource-group`,
`--aca-environment` (requires the resource group), and `--postgres-zone` refine
checks. AVM PostgreSQL zone `-1` omits the zone property; 0 is invalid. No
automatic location, zone or SKU changes are made.

`--aca-planned-environments` is the **incremental** number of managed
environments to create in the region (use `0` when only reusing one).
When an existing environment is supplied, `--aca-planned-consumption-cores`
is the **additional peak** Consumption cores not already included in current
usage. For example, three additional apps each at 0.25 vCPU and maximum one
replica would require `0.75` additional cores, provided none are already
counted. Missing planned values, absent metrics, ambiguous data and inaccessible
or not-yet-created environments are unknown, never treated as zero.

The report does not print the IP, tenant, subscription, resource names,
principal identifiers, raw CLI responses, or errors.
It returns `confirmed`, `blocked`, or `unknown`, a sanitized reason, next step
and elapsed seconds since start. Exit codes: 0 all confirmed, 1 unknown present,
2 blocked present. A fresh ARM subscription GET compares the selected
subscription and expected tenant, and Graph `/me` compares the signed-in user
to the expected object ID. Graph `/me` is only attempted in Azure public cloud;
service principals and unsupported clouds remain unknown. These reads do not
prove deployment permissions or application identity. RBAC, policy, total
cost, PostgreSQL quota, allocation, consent, bootstrap and TLS readiness require
further review.
ACA compares current usage plus the supplied increment against exactly
`ManagedEnvironmentCount` (regional) and `ManagedEnvironmentConsumptionCores`
(existing environment), and includes sanitized numeric comparisons where
available. A confirmed single quota comparison is **not** proof of overall
quota sufficiency, deployability or allocation.
PG version, SKU and zone listings are independent facts and do not establish
their combined deployability. Empty `supportedZones` is unknown, not a zone
failure or capacity finding. Query errors,
timeouts, and malformed or empty SKU listings are **unknown**, never zero
capacity or insufficient quota. Unknown results distinguish sanitized timeout,
CLI error, invalid JSON, and executable failures without exposing stderr.

The script calls only Azure CLI `account show`, `group show` (if supplied),
`provider show`, `az rest --method get` for ARM subscription and Graph `/me`,
PostgreSQL `flexible-server list-skus`, regional `containerapp list-usages`, and
`containerapp env list-usages` (if supplied). These are read operations.
Microsoft.KeyVault provider
registration is included because MCP uses a dedicated Key Vault secret. The
script disables dynamic extension installation and CLI telemetry for the
subprocesses. On Windows it prefers the
bundled Azure CLI Python executable at
`C:\Program Files\Microsoft SDKs\Azure\CLI2\python.exe -IBm azure.cli`.
It does not log in, select/set a subscription, register providers, provision
anything, or perform Azure or Graph writes. Local Azure CLI cache/config reads may occur.
Use `--timeout` to bound each read; the total runtime may be the sum of several
timeouts. This report is not deployment authorization.

`python -m unittest discover -s scripts -p 'test_*.py'` runs separate synthetic
tests without network or Azure credentials.
