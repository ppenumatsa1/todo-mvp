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

1. Use only a replacement explicitly marked ready in the coordinator's
   handoff. The POC owner accepted physical-device verification of the exact
   signed TaskHarbor v4 APK and waived native ARM64 system-image execution.
   The [acceptance record](../verification/acceptance-results.md) preserves
   that decision, the emulator infrastructure failure and the distinct
   execution contexts; a build alone is not device acceptance.
2. Transfer that exact APK through the approved Google Drive/Files route and
   use the phone's already-approved installer. The versionCode 4 repair uses
   the original signing certificate, so Android should offer **Update** for
   the existing package. Do not enable Developer Options/USB debugging, change
   corporate compliance settings, disable Play Protect, or bypass security
   warnings. If policy blocks installation, use the organization's approved
   distribution route rather than weakening the device.
3. Open **TaskHarbor** and sign in with an approved acceptance actor. The app
   opens the system browser for the Microsoft Entra authorization-code flow
   with PKCE and returns through `todomvp://auth`. A browser that never returns
   usually means the redirect is not registered exactly on the mobile
   public-client registration or browser interoperability (see
   [the mobile README](../apps/mobile/README.md)). Chrome worked in the owner's
   physical-device test; the earlier Brave return failure has no proven
   root cause.
   Never paste tokens into notes or tickets.
4. For each manual case record the date, time zone, Android version, device
   class (not serial number), APK hash, actor role, case and observed result.
   Keep credentials, private identifiers and personal data out of evidence.
   Link privacy-reviewed synthetic screenshots/recordings from approved
   external storage rather than committing the media.
5. Remove the app afterwards through Android Settings when acceptance is
   finished and removal is desired.

For an authorized disposable emulator only, use
`adb -s <emulator-serial> install -r <exact-signed-apk>` and collect cold-launch
logcat, foreground process/UI observations, and the installed APK hash.
`INSTALL_FAILED_NO_MATCHING_ABIS` means the image cannot execute the ARM64
artifact. A different signing certificate causes
`INSTALL_FAILED_UPDATE_INCOMPATIBLE`; reconcile the artifact/signing source,
and do not uninstall the owner's phone app as a diagnostic shortcut.

## MCP Inspector and delegated acceptance

Reuse the deployed `/mcp` URL and approved static Inspector registration.
The [MCP setup](../services/mcp/README.md#inspector-0172) pins all 0.17.2
components, sets the exact loopback origin, retains proxy authentication and
uses Direct OAuth with the normal `/oauth/callback` SPA redirect.

After deployment, the exact HTTPS `/mcp` resource must also be an identifier
URI on the existing MCP resource app, alongside its original `api://` URI.
The observed `AADSTS9010010` was resolved by this same-app alias only; scopes,
audience, roles, grants and security policy were unchanged. Do not add a
facade, omit resource metadata, disable proxy auth, export browser tokens, or
substitute an app-only call for delegated/OBO acceptance.

Keep actor profiles isolated. Start with a read-only own-project call, then
use existing synthetic fixtures and stable request IDs for mutations. If a
tool reports an error after a possible write, reconcile the actual task
before retrying; retain the same request ID on an uncertain retry. A new
request ID can duplicate a write. The same-ID cross-client sequence is
Inspector create, native edit, Web complete, then Inspector read. This A6
sequence and its video are deferred to Prototype, not required for POC merge.
Anonymous native-launch footage is not evidence that this sequence passed.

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
