# API

Use Python 3.12: run `pip install -r requirements-pinned.txt` then `uvicorn app.main:app`
from this directory. The `requirements.in` and `requirements-dev.in` files declare constraints; the
universal pinned files resolve dependencies for Python 3.12 on Windows and Linux.
`GET /health` is unauthenticated and is a process liveness check only.

Configure `ENTRA_TENANT_ID` (tenant UUID), `ENTRA_AUDIENCE` (v2 API access-token audience,
typically API client ID), `ENTRA_ALLOWED_CLIENT_IDS` (comma-separated authorized web,
mobile and MCP client IDs), `ENTRA_ALLOWED_USER_IDS` (comma-separated caller object IDs),
and optionally `ENTRA_REQUIRED_SCOPE` (default
`access_as_user`). Only signed Entra v2 delegated access tokens with the configured
issuer, tenant, audience, `azp`, scope and expiration are accepted. The caller must be
allowlisted and have the API's `User` or `Admin` app role. `Admin` in the
API app roles permits selecting another owner's object ID; ordinary users cannot.
Token validation obtains signing keys only from the configured tenant's Microsoft
endpoint. No development authentication bypass is provided.

`GET /me` derives `is_admin` from that validated API principal. Standard users
receive no user directory. Configure `ENTRA_USER_LABELS` privately as a JSON
object mapping every existing allowlisted object ID to a distinct display name
(the POC aliases are Alice, Bob, Charlie and Admin). Only Admins receive other
users' names/IDs for the named-user picker; clients default to their own data
and never expose raw owner-ID entry. The mapping grants no permissions and
requires no Graph consent or database migration. Missing or invalid mapping
returns an explicit 503 for Admin context rather than an ID-based fallback.

For browser clients set `CORS_ALLOWED_ORIGINS` to a comma-separated list of exact
origins such as `https://app.example.com`; no wildcard or credentials are allowed.
It defaults to no cross-origin access. Browser preflight permits Authorization,
Content-Type, X-Request-ID, X-Confirm-Destructive and Idempotency-Key; only
X-Request-ID is the API's idempotency header.

Configure `PGHOST`, `PGPORT` (default 5432), `PGDATABASE`, `PGUSER` (the runtime
managed identity's PostgreSQL principal name), `PGSSLROOTCERT` (path to a trusted
PostgreSQL CA bundle), and optionally `AZURE_CLIENT_ID` (user-assigned managed identity).
The container defaults `PGSSLROOTCERT` to `/etc/ssl/certs/ca-certificates.crt`;
override it with a mounted bundle if your server's CA is not in that trust store.
The API uses managed identity to obtain a fresh Azure Database for PostgreSQL token
for every connection, with `sslmode=verify-full` and no stored database password.
The deployment must mount the CA file and allow network access to Entra and PostgreSQL.

Provision PostgreSQL Entra authentication, an Entra administrator and a database.
Using a **separate** privileged bootstrap/migration identity, create the runtime
managed-identity PostgreSQL principal, run `migrations/001_initial.sql` once, and grant
the runtime principal CONNECT on the database, USAGE on the schema, and
SELECT/INSERT/UPDATE/DELETE on `projects` and `tasks`, plus SELECT/INSERT/UPDATE on
`mutation_receipts`. Do not grant CREATE or schema
ownership to the runtime identity. Migration execution and role provisioning are
deliberately not performed by API startup. Use verified TLS for bootstrap as well.
The SQL is a one-time initial migration, not an idempotent startup script.

Active views exclude completed tasks and tasks in archived projects; history includes
either. `today` selects due and overdue tasks through the local calendar date, `upcoming` dates strictly after
today, using `timezone` (default UTC); instants are converted before date comparison.
Today orders older due dates first, followed by creation time and ID for stable ties.
Date filters use those same local dates. Archiving preserves tasks, but creating or
moving tasks into an archived project is rejected. Deleting a project atomically
unfiles its tasks. The contract does not otherwise define today/upcoming boundaries,
search fields, ordering, or HTTP error/status details; these are API choices.

All POST, PATCH and DELETE requests require `X-Request-ID` with a UUID generated
once per logical action and reused for retries. DELETE also requires
`X-Confirm-Destructive: true` after explicit user confirmation. A request ID is scoped
to the authenticated actor. Repeating the same method, path, selected owner and JSON
body replays the original success response; a different request with the same ID
returns 409. Receipt insertion, effect, and response recording share a transaction,
including on concurrent retries. Clients should retain the ID through uncertain
outcomes, replay it, then use GET/list for readback. Failed requests are rolled back
and may be retried. Receipts persist indefinitely; provision storage and an agreed
retention policy before production. Receipts contain actor IDs, request IDs, request
fingerprints and complete successful response bodies, including task descriptions;
restrict database access and backups accordingly. A client-supplied confirmation is an explicit
decision assertion, not independent proof that a human actually confirmed.

Install test and quality dependencies with `pip install -r requirements-dev-pinned.txt`.
From this directory run `python -m ruff format --check app tests`,
`python -m ruff check app tests`, `python -m mypy app`, and `python -m pytest`.
Tests use isolated SQLite and a deterministic in-memory JWT signing key; these are
test-only dependency overrides and never runtime authentication/database fallbacks.
For the optional PostgreSQL integration test set `API_TEST_POSTGRES_DSN` to a
SQLAlchemy psycopg URL for an **empty disposable database** with permission to
create roles, then run `pytest`. The test applies the migration, tests a restricted
runtime role and removes the role; it leaves the tables in that database. It does not
test managed identity or verified TLS. Real Entra validation requires provisioned resources.
