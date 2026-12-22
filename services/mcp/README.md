# Delegated MCP service

This is a stateless Streamable HTTP MCP resource server, not a database client.
Every business call exchanges the validated MCP user token using MSAL Python
confidential-client OBO and calls the existing Task API with the resulting
API-audience delegated token. The API independently enforces user and Admin
roles, user allowlisting, and owner isolation. Never forward the MCP token to
the API, give this service database credentials, or use app-only permissions.

## Entra setup

1. Single-tenant MCP resource/confidential app: enable v2 access tokens; expose
   `api://<MCP_CLIENT_ID>/access_as_user`; attach a certificate and securely
   mount its unencrypted PEM private key to the container. Restrict key access
   to UID 10001. Give this app delegated
   `api://<API_CLIENT_ID>/access_as_user` and grant consent. Authorize the MCP
   client on the Task API; assign users the required Task API User/Admin roles.
2. Register Inspector as a public client with authorization code + PKCE, and
   permission to the MCP delegated scope. Assign users to the MCP app if
   assignment is required. Grant consent. Do not configure dynamic registration.
   Pin `@modelcontextprotocol/inspector@0.17.2`; open its web UI at
   `http://127.0.0.1:6274` and register exactly
   `http://127.0.0.1:6274/oauth/callback` as a **Single-page application**
   redirect, not mobile/desktop. Inspector's web bundle redeems the code with
   browser `fetch`, so Entra requires SPA CORS for that redirect. Supply
   the pre-registered Inspector client ID and MCP scope in Inspector OAuth
   settings. `localhost` is a different origin and redirect.

The callback and static-client path were checked in the bundled 0.17.2 source.
Locally starting 0.17.2 with `HOST=127.0.0.1` exposed the web UI on 6274 and
proxy on 6277; GET `/oauth/callback` returned 200. Both listeners were stopped.
The callback is an SPA route; this check did not redeem an authorization code.
Live Inspector discovery, Entra authorization/consent, and OBO are not proven
without tenant credentials; verify compatibility in the target tenant. Entra
and Inspector may differ in resource-indicator handling: Inspector sends the
MCP URL as `resource` in both authorize and token requests; its interoperability
with Entra v2 is unverified. See the [Entra authorization code flow](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-auth-code-flow).
The service publishes
RFC 9728 metadata and a `WWW-Authenticate` challenge, and does not implement
OAuth client registration.

## Configuration

All required:

| Variable | Value |
|---|---|
| `ENTRA_TENANT_ID` | Tenant UUID |
| `ENTRA_CLIENT_ID` | MCP app client UUID, also incoming v2 token audience |
| `ENTRA_ALLOWED_CLIENT_IDS` | Comma-separated Inspector client UUIDs |
| `ENTRA_REQUIRED_SCOPE` | Scope claim, default `access_as_user` |
| `ENTRA_CLIENT_CERTIFICATE_PATH` | Path to mounted PEM private key |
| `ENTRA_CLIENT_CERTIFICATE_THUMBPRINT` | Certificate SHA-1 hex thumbprint |
| `API_BASE_URL` | Task API origin/base URL; HTTPS except loopback |
| `API_SCOPE` | `api://<API_CLIENT_ID>/access_as_user` |
| `MCP_PUBLIC_URL` | Externally reachable HTTPS URL ending `/mcp` |
| `PORT` | Optional listening port, default 3000 |

Use TLS at the trusted ingress, prevent direct untrusted access to the
container, and never put credentials in the image, command line, or logs. The
service allows browser requests only from the two default Inspector loopback
origins and accepts non-browser callers without an Origin header. `/health` is
liveness only. The SDK enforces that the `Host` header exactly matches the
authority in `MCP_PUBLIC_URL`; configure ingress to preserve that host. It also
enforces the Inspector Origin allowlist. All `/mcp` methods require a valid
delegated bearer token. A JWKS connectivity failure returns 503 rather than
mistaking an identity-provider outage for an invalid credential.

## Mutation safety

All POST/PATCH/DELETE tools require the caller to supply `request_id` (UUID);
keep it stable on uncertain retry and read back the result. Do not automatically
retry with a new UUID. DELETE additionally requires `confirm=true`, only after
the human explicitly approves that exact deletion. These map to the API's
`X-Request-ID` and `X-Confirm-Destructive` headers. The confirmation flag is
caller-supplied, not proof of human intent. Durable replay, conflict checks, and
authorization are API responsibilities; the MCP service does not maintain a
local journal. The agent/client must retain the request ID across restarts for
reconciliation. Archived-project reminders remain excluded by the API.
Named rename/archive/unarchive, complete/reopen/move, and reminder set/clear
tools are thin wrappers around the same API PATCH operations.

## Development

From `services/mcp`, create a Python 3.12 virtual environment and install
`requirements-dev.txt`. Run `ruff format --check .`, `ruff check .`,
`mypy --ignore-missing-imports app.py config.py identity.py tools.py`,
`python -m compileall -q app.py config.py identity.py tools.py`, and `pytest`.
Build the container from this directory with `docker build -t todo-mcp .`.
