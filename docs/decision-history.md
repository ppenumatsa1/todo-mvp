# Decisions and change history

## Decision records
| Date | Decision | Rationale and limits |
| --- | --- | --- |
| 2026-12-22 | Independent React, Expo, FastAPI and MCP services. | Shared REST authority; no Factory runtime or embedded model. |
| 2026-12-22 | Public-network POC with Entra-only PostgreSQL, Azure-services rule and one approved operator IPv4. | Explicitly authorized POC; Azure-wide service access is acknowledged. |
| 2026-12-22 | North Central US; Central US then East US 2 only for confirmed capacity constraints, same small SKU and estimated total under USD 100/month. | No automatic fallback for unknown quota or failed queries. |
| 2026-12-22 | Active reminder polling, session deduplication, separate date-only and aware instant fields. | No background/push guarantee. |
| 2026-12-22 | Archived tasks absent from active lists and reminders, including when history is open; history includes incomplete archived tasks. | Unarchive restores eligibility without rewriting metadata. |
| 2026-12-22 | MCP client certificate is a Container Apps secret from a `@secure()` parameter; the foundation has no Key Vault. | Tenant policy forces Key Vault public access off and private endpoints exceed the POC scope and budget. The secret is encrypted at rest by the platform and never in Git, environment variables or outputs; this is a POC tradeoff. |
| 2026-12-22 | Mobile pins scoped npm overrides for vulnerable transitive packages and adapts six installed Metro, `simple-plist` and Expo CLI files with a fail-closed postinstall script. | No fixed versions exist inside the original dependency ranges. The script requires exact package versions and expected source text, is tested, and CI scans the adapted files. Reevaluate it on every Expo or Metro upgrade. |
| 2026-12-22 | Device acceptance uses a release APK for `arm64-v8a` only, signed with a project-local POC key kept outside Git, with public client settings compiled in. | The owner supplies the device and no Metro is needed. It is not a store or production trust identity, and iOS is not built. |
| 2026-12-22 | GitHub Actions jobs run on pinned `ubuntu-24.04` instead of `ubuntu-latest`. | `ubuntu-latest` moved to 26.04, where the pinned Python 3.12.10 is not available. Revisit the runner and Python pins together. |
| 2026-12-22 | Semgrep 1.99.0 runs from the official container image pinned by digest, not from a `pip` install. | The pip package imports `pkg_resources`, which current setuptools releases no longer ship, so hosted jobs failed. The image bundles its own runtime. Update the digest deliberately when upgrading Semgrep. |

## Applicability and deferred controls
POC profile applies. Prototype-only controls and Phase Two features are
deferred. Missing required POC security or acceptance evidence is not waived.

## Change history
Initial implementation originates from the approved Phase One specification.
Revision-bound observations belong in the acceptance record.
