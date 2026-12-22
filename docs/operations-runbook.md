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

## Android release APK for device acceptance
The mobile acceptance artifact is a signed release-variant APK with the
JavaScript bundle embedded; it needs no Metro or development server. It targets
`arm64-v8a` only and is signed with a project-local POC key kept outside Git.
The public mobile client settings (tenant, public-client application ID, API
scope and HTTPS API URL) are compiled in at build time. It contains no secret,
and release builds never allow HTTP.

Before installing, compare the file's SHA-256 with the value in the
[acceptance record](../verification/acceptance-results.md) or the coordinator's
handoff (`Get-FileHash -Algorithm SHA256 <apk>` on Windows, `sha256sum <apk>`
elsewhere). Do not install a file whose hash differs.

1. With USB debugging enabled and the device authorized, run
   `adb install -r todo-mvp-release.apk`.
   - `INSTALL_FAILED_UPDATE_INCOMPATIBLE`: an app with the same package signed
     by another key is installed. Run `adb uninstall com.todomvp.mobile` and
     retry; tokens live only in memory, so nothing is lost.
   - `INSTALL_FAILED_NO_MATCHING_ABIS`: the device is not 64-bit ARM.
2. Without `adb`, copy the APK to the device, open it from the Files app, allow
   "Install unknown apps" for that app when Android prompts, and confirm. If
   Play Protect reports an unrecognized developer, choose "Install anyway" only
   after the hash matched. Remove the unknown-apps permission afterwards.
3. Open **Todo MVP** and sign in with an approved acceptance actor. The app
   opens the system browser for the Microsoft Entra authorization-code flow
   with PKCE and returns through `todomvp://auth`. A browser that never returns
   usually means the redirect is not registered exactly on the mobile
   public-client registration (see [the mobile README](../apps/mobile/README.md)).
   Never paste tokens into notes or tickets.
4. For each manual case record the date, time zone, Android version, device
   class (not serial number), APK hash, actor role, case and observed result.
   Keep private identifiers, tokens, task data and screenshots out of Git.
5. Remove the app afterwards with `adb uninstall com.todomvp.mobile` or
   Android Settings.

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
