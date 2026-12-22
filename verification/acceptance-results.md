# Acceptance matrix and results

## Run context
- Profile: POC; candidate source revision for the recorded local checks and release APK: `0869680b539708e466f7b21463be318a7bd2dcbd`. Later commits change only documentation, repository attributes and the CI runner and Semgrep invocation; application, infrastructure and dependency files are unchanged. Its server, web, infrastructure, script and contract files are identical to `e545c15fd23d0c2d4363a603bcf47e2e0c9a7fd1`, the revision the coordinator built and deployed. Observed deployed image digests are recorded by the coordinator outside Git and are unverified here.
- Environment: synthetic data; deployed configuration and private evidence kept outside Git.
- Operator: authorized project owner; builder and verifier independence not claimed.
- Start: 2026-12-22 10:05:27 -06:00. Initial native trust wait: approximately
  10:06-10:22 -06:00. Through 12:58 CST the elapsed wall time was approximately
  170 minutes, including implementation, verification and coordination.
  Active and coordination time were not separately measured; end time is pending.
  Observed bottlenecks: the native Android route (Windows path-length failures
  in a deep checkout, then a 12-minute release build from a short path), mobile
  dependency advisories that needed compatibility adaptations, a Key Vault
  policy conflict found during provisioning, and two hosted-CI failures that
  local runs could not show (a runner image without the pinned Python build and
  a Semgrep pip dependency incompatibility).

## Requirement and case matrix
| Case | Expected result | Result | Observation / evidence |
| --- | --- | --- | --- |
| A1 | Real delegated sign-in and token denial. | unverified | Live actor and client flows not tested. |
| A2 | Project/task data and date views. | unverified | Deployed authoritative effects not tested. |
| A3 | Web and native foreground reminders and task move. | unverified | Real device and timed popup not tested. |
| A4 | Edit/complete/reopen/delete and reminder suppression. | unverified | Deployed workflow not tested. |
| A5 | Archive/unarchive/delete with all metadata preserved. | unverified | Deployed workflow not tested. |
| A6 | MCP create to native edit to web completion and MCP read. | unverified | Real OBO and cross-client journey not tested. |
| A7 | Cross-user access denial. | unverified | Real actors and protected effects not tested. |
| A8 | Explicit Admin cross-user management. | unverified | Real Admin and protected effects not tested. |
| A9 | Two IANA zones and actual foreground popup. | unverified | Live popup and local-day boundary cases not tested. |
| A10 | Restart, persistence, observability and candidate CI/provenance. | unverified | Deployment and candidate security evidence not yet observed. |

## Verification coverage
Functional, security, telemetry, structural and deployment results must be
recorded separately against the exact candidate revision. Local fixtures are
not live authentication or deployed acceptance. Mandatory scan findings of
Critical/High, unknown severity, or missing required evidence block dependent
operations. Manual cases must retain safe actor, input, expected/observed
effects and evidence without tokens, private mappings, screenshots or task data.
There is no AI/model evaluation in this application.

Local results for candidate source commit `0869680b539708e466f7b21463be318a7bd2dcbd`
and hosted results for pull-request head `dd97379a443f27ea45ddec32135a80c9007166b3`
are below. Later commits change documentation only. They are synthetic and not
live acceptance.

| Category | Check | Result |
| --- | --- | --- |
| Functional | API format, lint, mypy and 9 tests against disposable PostgreSQL 17 with the pinned development requirements | passed |
| Functional | Web format, lint, typecheck, build and 23 tests (Linux container, Node 22.23) | passed |
| Functional | Mobile `npm ci`, 12 tests, format, lint, typecheck and Android JavaScript export (Linux container, Node 22.23; Windows, Node 22.24) | passed |
| Functional | MCP format, lint, mypy and 6 tests | passed |
| Functional | 14 preflight tests, 6 evidence-evaluator tests and Bicep lint | passed |
| Security | Gitleaks 8.30.1 on staged files | passed, no findings |
| Security | OSV-Scanner 2.7.1 over six dependency inventories (mobile 692, web 321, API 36 runtime and 49 development, MCP 34 runtime and 45 development packages) evaluated with the pinned gate | passed, no findings |
| Security | Semgrep 1.99.0 `p/security-audit` over 28 tracked application source files and the six adapted installed dependency files | passed, no findings |
| Functional | Hosted `CI` workflow on the pull-request head: API against a PostgreSQL service, MCP, web and mobile clients, three image builds, preflight, Bicep lint and structure validation | passed |
| Security | Hosted `Candidate security` workflow on the same head: Gitleaks, OSV-Scanner over six inventories and Semgrep, with the coverage evaluators including the six installed adapted files | passed |
| Security | CodeQL | unverified: default setup has no languages and GitHub rejected language selection while the default branch has no source |
| Security | Dependabot security updates, secret scanning and push protection | enabled in repository settings (read back); no finding exercised them |
| Structural | Pinned POC project-compliance validator | passed (structure only) |
| Telemetry | Privacy-safe telemetry and deployed observability | unverified |

A release-variant APK for `arm64-v8a` was built from a `git archive` export of that
commit (`apps/mobile` tree `c4043dbfcf48cad80d8aefd879ea1f27b5dddc39`, `contracts`
tree `e33c4824942f6584bedae63baf31d7cea75cd66c`) in a short working path. Public
client settings were compiled in from protected configuration, and the APK was
signed with a project-local POC key kept outside Git (signer certificate SHA-256
`85be5ab10ed82b3ff1503aae9f5d99b3aadc5a5d9e4b833c342c2b45019a81c0`). Two builds,
one from a CRLF export and one from an LF export, produced byte-identical APKs.
Static checks passed: APK Signature Scheme v2 and v3 verification with one
signer, 16 KB zip alignment, package `com.todomvp.mobile`, SDK 24 to 35, not
debuggable, only the `INTERNET` and `VIBRATE` permissions plus the app-internal
receiver permission, no cleartext-traffic flag, backup disabled, the `todomvp`
scheme, and an embedded Hermes bundle that contains the HTTPS API host and the
public client settings and no local-HTTP switch. Artifact SHA-256:
`314C8E9A0898CF5BE12352D0E17EEDB311B4240D61AB032EAAEA1A78C229A5AA`; size
22,021,276 bytes. The APK has not been installed or run on a device in this
record, so native sign-in, reminder popups, editing and cross-client journeys
(A1, A3, A6 and A9) remain unverified.

The mobile compatibility script and scoped overrides remediate the dependency
advisories found by the first OSV scan; the Semgrep finding from the first scan
was remediated in the web nginx configuration. These results apply only to the
candidate above.

## Summary and gaps
All live acceptance remains unverified. Coordinator owns real deployment,
device/actor testing, evidence and final merge coordination. Known gaps:
- CodeQL has no configured language and cannot be configured until the default
  branch contains source, so its coverage of the candidate is unverified.
- Real Entra sign-in, the on-behalf-of exchange, the MCP Inspector connection
  and device execution are untested here. The confirmation header and request
  ID are caller assertions, not proof of human intent.
- Deployed runtime behavior, including access to the mounted MCP certificate by
  the non-root user, is outside this record.
- The npm lockfiles resolve through a public Microsoft package feed with pinned
  integrity hashes; regenerate them against the default registry from an
  unrestricted network if that feed becomes unavailable.
- The mobile compatibility script modifies installed dependency files. It is
  fail-closed and scanned, but must be reevaluated when Expo or Metro change.
