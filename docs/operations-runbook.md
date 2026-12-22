# Deployment and operations runbook

## Scope and authorization
The coordinator is the sole Azure/Graph writer. Only approved subscription,
regions, small SKU and estimated budget are authorized. POC infrastructure
uses public endpoints; PostgreSQL firewall is the Azure-services special rule
plus one explicitly approved operator IPv4. Entra authentication and verified
TLS remain mandatory. Private parameters and secrets stay outside Git.
See the [canonical identity flow](technical-design.md#canonical-end-to-end-identity-flow-when-identity-applies).

## CI/CD and infrastructure
Infrastructure lives under `infra/`; project-owned preflight is read-only by
default. Automated quality, secrets, SAST, dependency and structural checks
must run for the actual candidate, with missing evidence recorded separately.

## Deploy
1. Select the exact source revision and artifact digest.
2. Verify scope, preflight, configuration and required scan outcomes. Never
   treat unknown quota or a SKU listing as proof of capacity.
3. Use the parameterized project infrastructure and documented deploy interface.
4. Record observed revisions/digests and sanitized outcomes; never blindly
   retry an ambiguous write. The coordinator performs cloud mutations.

## Smoke and verify
Check web, API and MCP health and an authenticated authorized workflow, actual
database effects, privacy-safe telemetry and A1-A10 as applicable. A health
endpoint alone is not functional or identity acceptance.

## Rollback and recovery
The owner authorizes rollback to a known prior image/revision. Verify the
restored state and reconcile database effects before any retry; infrastructure
rollback does not automatically undo data effects.

## Troubleshooting and escalation
| Symptom | Safe action |
| --- | --- |
| PostgreSQL unreachable | Check whether tenant automation stopped it first; inspect network, identity and TLS without exposing credentials. |
| Ambiguous provisioning result | Read actual resource state before another write. |
| Sign-in/authorization fails | Check configured issuer, audience, scopes, client and role, without logging tokens. |

## Operations ownership
The project owner operates and monitors this POC. Unverified controls and
evidence gaps remain visible in the acceptance record.
