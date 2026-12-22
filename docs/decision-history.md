# Decisions and change history

## Decision records
| Date | Decision | Rationale and limits |
| --- | --- | --- |
| 2026-12-22 | Independent React, Expo, FastAPI and MCP services. | Shared REST authority; no Factory runtime or embedded model. |
| 2026-12-22 | Public-network POC with Entra-only PostgreSQL, Azure-services rule and one approved operator IPv4. | Explicitly authorized POC; Azure-wide service access is acknowledged. |
| 2026-12-22 | North Central US; Central US then East US 2 only for confirmed capacity constraints, same small SKU and estimated total under USD 100/month. | No automatic fallback for unknown quota or failed queries. |
| 2026-12-22 | Active reminder polling, session deduplication, separate date-only and aware instant fields. | No background/push guarantee. |
| 2026-12-22 | Archived tasks absent from active lists and reminders, including when history is open; history includes incomplete archived tasks. | Unarchive restores eligibility without rewriting metadata. |

## Applicability and deferred controls
POC profile applies. Prototype-only controls and Phase Two features are
deferred. Missing required POC security or acceptance evidence is not waived.

## Change history
Initial implementation originates from the approved Phase One specification.
Revision-bound observations belong in the acceptance record.
