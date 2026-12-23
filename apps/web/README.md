# TaskHarbor web client

TaskHarbor is the display name of the Phase One To-Do MVP. The branding does not change package identifiers, deployed URLs or Entra configuration.

## Bootstrap

Requires Node 22 and npm. Run `npm ci`, configure `public/config.js`, then `npm run dev`. Checks: `npm run format:check`, `npm run lint`, `npm run typecheck`, `npm run build`, and `npm test`. Configuration is public, never put a secret in it.

| `config.js` property | Value |
| --- | --- |
| `tenantId` | Entra tenant ID |
| `clientId` | Entra web SPA application client ID |
| `apiBaseUrl` | Task API origin/base path, no trailing slash required |
| `apiScopes` | e.g. `["api://<API_CLIENT_ID>/access_as_user"]` |
| `redirectUri` | Exact registered SPA redirect, default `window.location.origin + "/"` |
| `postLogoutRedirectUri` | Exact registered sign-out landing URI, default `window.location.origin + "/"` |

Register each deployment's exact URL, including local dev `http://localhost:5173/`, as an Entra **Single-page application** redirect. Set the post-logout URI too. MSAL Browser uses authorization code + PKCE, session storage and delegated tokens; no client secret or simulated auth. Grant/consent the API delegated permission, configure API allowed-client list with the web client ID, and assign API `User` or `Admin` role and allowlist the caller OID per API policy. Only an Admin can request another owner's UUID; enforcement is server-side. The API must allow the web origin, methods, and `Authorization`/`Content-Type` headers in CORS. HTTPS is required in production. For auth redirects the origin must serve the app at `/`; adjust config and hosting together for other paths.

The API base URL must use HTTPS; HTTP is accepted only for `localhost`, `127.0.0.1`, or `[::1]` during local development.

Docker (build context `apps/web`): `docker build -t todo-web .`. At startup the container generates public `config.js` from `PUBLIC_ENTRA_TENANT_ID`, `PUBLIC_ENTRA_CLIENT_ID`, `PUBLIC_API_BASE_URL`, `PUBLIC_API_SCOPES` (comma-separated), `PUBLIC_REDIRECT_URI`, and `PUBLIC_POST_LOGOUT_REDIRECT_URI`. Empty redirect values default to the browser origin plus `/`. The script JSON-escapes values with jq; never put secrets in these variables. For local Vite, edit `public/config.js` instead. Nginx marks config no-store. The API CORS allowlist must also permit `X-Request-ID` and `X-Confirm-Destructive`.

## Behavior and limitations

Every sign-in starts in the current user's own workspace. The authenticated
`GET /me` response controls an Admin-only **View user** picker with display
names; ordinary users see no owner controls. The directory is configured only
on the API, never in public `config.js` or the JavaScript bundle. Failed or
malformed user context is shown explicitly with a retry action, not an
ID-entry fallback. Changing users is disabled during an in-flight or uncertain
mutation; retries retain the original actor/owner/request ID. API authorization
remains authoritative, and account changes remount the workspace.

The view timezone defaults to the device IANA zone and can be changed in Filters. Date-only values stay date-only. Date-and-time fields use the device's local timezone and become RFC 3339 instants; displayed instants use the selected view timezone. Nonexistent local times are rejected; a repeated fall-back time requires an explicit first or second occurrence. Unchanged existing instants are preserved. Select an appropriate device timezone when entering an instant.

Foreground reminders are in-app notifications, checked immediately, every 15 seconds while visible, on focus/resume, and after successful mutations. They are deduplicated by owner, task ID and reminder instant for the current page session. They are not operating-system notifications and cannot fire while the page is closed or backgrounded. History is supplied by the API, including incomplete tasks in archived projects. Search and filters are server-side.

## POC-09 boundary

The client uses synchronous in-flight mutation suppression, confirms deletion and archival, and sends `X-Request-ID` on each mutation and `X-Confirm-Destructive: true` on confirmed deletes. It stores a pending operation, including its body, owner and ID, in browser local storage under the signed-in account/API key before sending; no token is stored there. Storage must be available for mutations. On uncertain outcome, the user can retry the identical operation with the same ID and refresh the original owner's lists. This persists through reloads but can be cleared by browser policy or the user, and should not be used on shared devices where local task data is sensitive. Concurrent tabs are not coordinated. The revised backend must enforce durable request-ID replay/conflict handling; this is not independently verified here. A client-supplied confirmation header is not independent proof of a human decision.

The client discards stale list results and reconciles reminders with the due endpoint; it suppresses reminders for completed tasks and projects known to be archived or not yet loaded. The API remains authoritative for eligibility and authorization.
