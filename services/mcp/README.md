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
   After deployment, add the exact `MCP_PUBLIC_URL` as a **second Application ID
   URI on this same app**, retaining `api://<MCP_CLIENT_ID>`. It must end in
   `/mcp` without a trailing slash and equal the protected-resource metadata
   `resource`. Inspector sends that HTTPS resource alongside the `api://`
   delegated scope; Entra must resolve both to the same app. Otherwise code
   redemption fails with `AADSTS9010010`. Keep v2 tokens, the existing scopes,
   audience, roles, grants and redirects unchanged. The target tenant accepted
   this alias under its existing v2-app policy. If tenant policy rejects it,
   report the error rather than weakening policy or creating an OAuth facade.
   Reconcile the alias if the deployed hostname changes.
2. Register Inspector as a public client with authorization code + PKCE, and
   permission to the MCP delegated scope. Assign users to the MCP app if
   assignment is required. Grant consent. Do not configure dynamic registration.
   Pin Inspector and its component packages as shown below; open its web UI at
   `http://127.0.0.1:6274` and register exactly
   `http://127.0.0.1:6274/oauth/callback` as a **Single-page application**
   redirect, not mobile/desktop. Inspector's web bundle redeems the code with
   browser `fetch`, so Entra requires SPA CORS for that redirect. Supply
   the pre-registered Inspector client ID and MCP scope in Inspector OAuth
   settings. `localhost` is a different origin and redirect.

### Inspector 0.17.2

A bare `npx @modelcontextprotocol/inspector@0.17.2` does not pin the component
packages: their caret ranges resolved to 0.17.5 during acceptance. Use an
isolated local directory outside the repository with this `package.json`:

```json
{
  "private": true,
  "dependencies": {
    "@modelcontextprotocol/inspector": "0.17.2"
  },
  "overrides": {
    "@modelcontextprotocol/inspector-client": "0.17.2",
    "@modelcontextprotocol/inspector-server": "0.17.2",
    "@modelcontextprotocol/inspector-cli": "0.17.2"
  }
}
```

Install with `npm install`. From that directory, launch in PowerShell 7:

```powershell
$env:HOST = '127.0.0.1'
$env:ALLOWED_ORIGINS = 'http://127.0.0.1:6274'
$env:MCP_AUTO_OPEN_ENABLED = 'false'
$bytes = [byte[]]::new(32)
[System.Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
$env:MCP_PROXY_AUTH_TOKEN = [Convert]::ToBase64String($bytes)
& .\node_modules\.bin\mcp-inspector.cmd
```

Keep proxy authentication enabled. The UI is on 6274 and proxy on 6277;
the explicit allowed origin prevents the proxy's `403 Invalid origin`.
Keep terminal session-token URLs private and out of screenshots/log evidence.

Open `http://127.0.0.1:6274`, verify the UI says 0.17.2, and configure:

| Setting | Value |
| --- | --- |
| Transport | Streamable HTTP |
| URL | Exact `MCP_PUBLIC_URL` |
| Connection type | Direct |
| OAuth client ID | Pre-registered Inspector SPA/public-client ID |
| Client secret | Empty |
| Scope | `api://<MCP_CLIENT_ID>/access_as_user` |
| Redirect | `http://127.0.0.1:6274/oauth/callback` |

Use the normal **Connect** flow. In the tested 0.17.2 client, Via Proxy
returned the upstream 401 without initiating OAuth. Guided/Quick Auth Debugger
use `/oauth/callback/debug`, which is not the registered redirect; do not add
it as a workaround. User credentials/MFA remain interactive in the isolated
actor profile.

Object parameters such as `task` and `changes` use JSON editors. For
`list_tasks.project_id`, enter valid JSON `null` for no project filter, a
quoted UUID for a project, or `"inbox"` for Inbox. Leaving this union editor
uninitialized caused an Inspector `trim` error that disabled Run Tool.
List results can display the cosmetic "No text block matches structured
content" warning; record the actual tool status and schema-valid result,
not the warning as a substitute for checking success.

Real authorization-code/PKCE, SPA-CORS redemption, MCP bearer validation,
MSAL OBO and an API-backed own-project read passed in the target tenant.
See the [acceptance record](../../verification/acceptance-results.md) for the
exact scope and remaining cases and the
[Entra authorization code flow](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-auth-code-flow)
for protocol details. The service publishes RFC 9728 metadata and a
`WWW-Authenticate` challenge; it does not implement OAuth client registration.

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
