# Acceptance matrix and results

## Run context
- Profile: POC; source and deployed image digests: unverified until recorded.
- Environment: synthetic data; deployed configuration and private evidence kept outside Git.
- Operator: authorized project owner; builder and verifier independence not claimed.
- Start: 2026-12-22 10:05:27 -06:00. Initial native trust wait: approximately
  10:06-10:22 -06:00. Through 11:30 CST the elapsed wall time was approximately
  85 minutes, including implementation, verification and coordination.
  Active and coordination time were not separately measured; end time is pending.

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

Local checks of preliminary source commit `42b1328f712930bce5bb222afb361a1b1bc0c82e`
included nine API tests with disposable PostgreSQL 17, 17 web tests and a web
build, eight mobile tests, 13 synthetic preflight tests, Bicep lint/build, and
a staged Gitleaks scan with no findings. A native debug APK was built locally;
its deployed configuration, device execution and source-to-artifact mapping
are not verified.

The initial OSV dependency scan found vulnerable dependencies; the initial
Semgrep scan produced an unclassified finding. These results do not pass the
security baseline. Remediation and a full scan of the final candidate remain
required. CodeQL default setup has no configured languages because GitHub
rejected language selection while the default branch has no source. Candidate
CodeQL coverage remains unverified.

## Summary and gaps
All live acceptance remains unverified. Coordinator owns real deployment,
device/actor testing, evidence and final merge coordination.
