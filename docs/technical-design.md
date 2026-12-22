# Technical design and architecture

## Scope and choices
The selected POC is independent of Factory runtime code. React web and Expo
native are public OAuth clients; FastAPI is the sole business/data boundary;
MCP forwards user-delegated operations to that API using Entra OBO. Azure
Container Apps, PostgreSQL, ACR, monitoring and managed identity are selected
under the approved capped-cost region/SKU scope. No AI runtime is selected.

## Stack and dependency versions
Runtime and exact dependency versions are recorded by component manifests and
lockfiles. The implementation interfaces are in [the API contract](../contracts/api.md).

## Architecture and interfaces
Nullable project association means Inbox. Each task/project belongs to one
tenant and user object ID; only an authorized Admin may select another owner.
Project deletion transactionally unfiles all owned tasks. Archived tasks are
available in history but never active views or reminders. Date-only values and
aware instants are distinct; timezone-dependent views use the requested IANA zone.

### Component and trust-boundary diagram
```text
Browser / native client --> | delegated Task API | --> PostgreSQL
Inspector --> | delegated MCP | -- OBO API token --> | Task API |
```

## 4+1 architecture views
| View | Perspective | Project reference |
| --- | --- | --- |
| Logical | API owns task/project and owner rules; MCP is a typed forwarding adapter. | [Interfaces](#architecture-and-interfaces) |
| Process | Authenticated requests and foreground polling; no background delivery. | [Data flow](#technical-and-data-flow) |
| Development | Independent web, mobile, API, MCP and infra directories; shared contract. | [Contract](../contracts/api.md) |
| Physical | Three distinct Container Apps and PostgreSQL; native app on device. | [Runbook](operations-runbook.md) |
| +1 Scenarios | Business journeys and denial cases. | [A1-A10](business-specification.md#core-acceptance) |

## User journey
Sign in, create or select a project, add/edit tasks, use views and search,
complete/reopen, then inspect history. Destructive actions require confirmation.
An active client displays due reminders and session-deduplicates them.

## Technical and data flow
Clients submit validated JSON to the API; API authenticates, authorizes owner,
performs a transactional PostgreSQL operation, and returns authoritative state.
Do not store secrets or private actor mappings in this public repository.
Uncertain remote writes must be reconciled, not automatically repeated.

## Canonical end-to-end identity flow (when identity applies)
```text
User -> Entra authorization code + PKCE -> Web or native -> API audience token
User -> Entra authorization code + PKCE -> Inspector -> MCP audience token
     -> MCP validates -> Entra OBO -> distinct delegated API audience token
Both paths -> API validates -> tenant/owner/role authorization
           -> managed identity + verified TLS -> PostgreSQL -> authorized effect
```
The API and MCP audiences differ. User roles, delegated scopes and permitted
calling client IDs are enforced server-side. The API's managed identity has
least-privilege data access; setup/migrations use a separate authority.
OAuth secrets/certificates are securely configured, never in public clients.
For this POC, the MCP certificate is supplied as a secure deployment parameter
and mounted from a Container Apps secret, encrypted at rest. This avoids a
Key Vault endpoint that tenant policy makes unreachable; the certificate
remains sensitive and must not enter source control, logs or deployment output.

## Verification design
Functional and domain tests, native/web builds, auth/denial and MCP tests,
PostgreSQL integration, IaC/preflight checks and mandatory secrets/SAST/
dependency scans are separate from live A1-A10 observations. No AI
evaluations apply. See [acceptance results](../verification/acceptance-results.md).

## Risks, observability, and recovery
Do not log tokens, private actor identifiers, task content or sensitive
configuration. Review telemetry and actual effects before acceptance.
Confirm a database was not stopped by tenant automation before diagnosing
connectivity. Missing or unknown required checks remain unverified, not passed.
