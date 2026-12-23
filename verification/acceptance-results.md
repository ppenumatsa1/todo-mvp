# Acceptance matrix and results

## Final POC disposition: approved merge with backlog

At 18:24 CST on 2026-12-22, the owner explicitly instructed that PR #1 be
merged and all remaining work be kept in the backlog. This supersedes the
earlier conditional hold below. POC delivery is accepted with documented
exceptions; incomplete observations are **deferred, not passed**.

The consolidated follow-up is
[issue #2: Prototype backlog](https://github.com/ppenumatsa1/todo-mvp/issues/2).
It tracks authenticated Android task/reminder/time-zone observations, actual
Admin named-owner selection, remaining authenticated screenshots, A6 and its
cross-client video, application/mobile telemetry, the separately reviewed
Software Factory efficiency proposal and dependency-adaptation maintenance.
No deferred functional case, new sign-in, video or emulator run is a POC
merge requirement. Previously passed cases and existing media are retained.

All ten ordinary application/security checks passed on evidence revision
`5de90c940f881b2401c56f0eb4744a04e6bb2841`:
[CI](https://github.com/ppenumatsa1/todo-mvp/actions/runs/51201285206) and
[Candidate security](https://github.com/ppenumatsa1/todo-mvp/actions/runs/51201284983).
The final documentation-only update receives the same applicable hosted checks;
no CI/security workflow, runtime source or security threshold is changed.
Existing CodeQL default setup is to be configured and verified on merged
`main` as the already-authorized post-merge activity, not a new acceptance gate.
The PR's merge metadata records the actual delivery timestamp and merge commit.
`agent-blueprints` remains untouched.

The historical observations and incomplete cases below remain explicit so
that POC scope acceptance is not mistaken for full functional verification.

## POC closeout scope, approved 2026-12-22

The owner explicitly approved the following POC boundary at 17:35 CST:

- Native ARM64 emulator execution is not required for POC acceptance. The
  exact v4 physical-device result below is accepted; the failed emulator
  infrastructure test is retained as a failure, not converted to a pass.
  The ARM64 diagnostic is now manual-only and is not a POC merge check.
  The existing application CI and candidate-security workflows are unchanged.
- A6, the same-task cross-client journey, and its end-to-end video are deferred
  to Prototype. They are not POC merge requirements.
- Remaining Android foreground-reminder and two-zone behavior, the Admin
  named-owner selector, and criterion-mapped screenshots remain in scope.
  Previously passed Web/MCP scenarios are reused rather than rerun for media.
- Marking PR #1 ready and merging is authorized once remaining in-scope
  acceptance and applicable checks pass, without another merge confirmation.
  Configure and verify the existing CodeQL default setup on `main` afterward.
  No PR assessment or `agent-blueprints` changes are authorized.

**Historical 17:35 closeout state: pending the remaining functional observations,
not pending merge permission; superseded by the final disposition above.**
The owner reported signing in as Alice and
functional use of the exact signed TaskHarbor v4 APK on the physical phone.
That is accepted owner-reported device verification, not instrumented phone
logcat or proof of every reminder/time-zone scenario.

At 17:40:33 CST, a bounded inspection independently reverified the installed
v4 hash and its enabled anonymous Sign In UI in the existing API 35 x86_64
emulator with official ARM translation. It had no authenticated actor session.
Therefore that inspection does not pass native reminders, two-zone behavior
or authenticated task operations. The exact v4 screenshot is linked below;
credential/MFA entry remains a human step, with no browser-token extraction,
phone Developer Options, USB debugging or compliance changes.

## Run context
- Profile: POC. Original application/release source: `0869680b539708e466f7b21463be318a7bd2dcbd`. Its server, web, infrastructure, script and contract files are identical to baseline deployed revision `e545c15fd23d0c2d4363a603bcf47e2e0c9a7fd1`; later documentation/CI changes did not change those original runtime files. The task-create repair is deployed from `a9b26f0`; the role-aware API `/me` context is deployed from `36456c6`; TaskHarbor Web is deployed from `ddbeb7d`. Android v4 source and exact-artifact evidence are recorded below. Private configuration remains outside Git.
- Environment: synthetic data; deployed configuration and private evidence kept outside Git.
- Operator: authorized project owner; builder and verifier independence not claimed.
- Implementation kickoff: 2026-12-22 10:04:57 CST (coordinator); implementation
  worker started at 10:05:27 CST. Initial native trust wait: approximately
  10:06-10:22 CST.
- Implementation ready for live acceptance: 2026-12-22 13:03:10 CST, when the
  final hosted CI run completed successfully. Candidate security completed at
  13:03:05 CST. Wall-clock implementation duration: approximately 2 hours
  58 minutes. Delivery handoff was received at 13:04:42 CST.
  Active, waiting and coordination durations were not separately measured.
  Observed bottlenecks: the native Android route (Windows path-length failures
  in a deep checkout, then a 12-minute release build from a short path), mobile
  dependency advisories that needed compatibility adaptations, a Key Vault
  policy conflict found during provisioning, and two hosted-CI failures that
  local runs could not show (a runner image without the pinned Python build and
  a Semgrep pip dependency incompatibility).
- Live acceptance resumed at the owner's request on 2026-12-22 at 13:26 CST.
  Order: Web sign-in and Alice workflow; Android sign-in/reminders; Inspector
  OAuth/OBO and the same-ID cross-client journey; Bob/Charlie isolation and
  explicit Admin operations; archive/project deletion; persistence and final
  checks. Reuse existing synthetic records after inspection rather than
  recreating or deleting them blindly. Full functional acceptance is not
  complete; the owner accepted POC merge with the remaining work in issue #2.
- Evidence links: [PR #1](https://github.com/ppenumatsa1/todo-mvp/pull/1),
  [final implementation CI](https://github.com/ppenumatsa1/todo-mvp/actions/runs/51143528880),
  [candidate security](https://github.com/ppenumatsa1/todo-mvp/actions/runs/51143529005),
  and [device installation instructions](../docs/operations-runbook.md#android-release-apk-for-device-acceptance).

## Requirement and case matrix
| Case | Expected result | Result | Observation / evidence |
| --- | --- | --- | --- |
| A1 | Real delegated sign-in and token denial. | passed for stated Web/MCP coverage and owner-reported v4 phone verification | Alice, Bob, Charlie and Admin signed in through separate Edge profiles. Bob completed real Inspector OAuth/OBO and an API-backed own-project read. Missing/invalid bearer denials passed for API and MCP. The owner successfully signed in as Alice and functionally used the exact signed v4 APK on the physical phone through Chrome. Three separately recorded API 35 ARM-translation cold launches reached enabled Sign In. No instrumented phone logcat or native ARM64 system-image result is claimed. |
| A2 | Project/task data and date views. | passed for Web coverage | Alice created two projects and five synthetic tasks with notes, priorities, labels and date-only/undated deadlines. Today returned the two due-today tasks plus the overdue task; Upcoming returned tomorrow's task. Text, priority, label, date and project filters passed after awaiting loaded results. Reload preserved the data; a separate timed Inbox fixture also passed. Renamed the travel project to Brazil Vacation 2027; all four remaining travel tasks displayed the new name and the moved Personal task stayed unchanged. |
| A3 | Web and native foreground reminders and task move. | partial; native authenticated observation pending | Actual Web popup first observed 19.478 seconds after its two-minute target, within the predeclared 20-second tolerance. Move to the second project retained one task and five total records. No repeated popup during the 18-second observation after dismissal. Startup is repaired and physical sign-in is accepted; the available emulator is signed out, so its native reminder/move is not yet observed. |
| A4 | Edit/complete/reopen/delete and reminder suppression. | partial; Web lifecycle passed | Edited, completed, found, reopened and deleted only expendable Inbox fixtures; metadata persisted. Completed-task reminder suppression passed. Deleted-reminder suppression was observed with a same-time positive control: the control popup appeared within the declared tolerance, while no popup for the deleted task appeared through 53 seconds after its deadline. There was one explicit 10.3-second observation gap; no reminder-check error appeared. |
| A5 | Archive/unarchive/delete with all metadata preserved. | passed for stated Web coverage | Archiving the travel project hid its four active tasks from All tasks and preserved them with metadata in History. Restoring it returned those four tasks unchanged. Admin deleted the separate expendable project; its active and completed tasks both became Inbox items with notes, labels, priority, due/reminder and completion metadata preserved, independently refetched by Alice. |
| A6 | MCP create to native edit to web completion and MCP read. | deferred to prototype by owner | The end-to-end cross-client lifecycle was not run and is not a current release-acceptance blocker. Track it for the prototype; the anonymous Android launch video does not prove A6. |
| A7 | Cross-user access denial. | passed for tested service and Web cases | Bob and Charlie saw only their own scope by default; foreign selection in Web was denied. Real MCP calls rejected foreign listing and direct-ID read/update/delete attempts: no-owner requests returned 404 and explicit foreign-owner requests returned 403 where applicable. Alice's protected rows/counts remained unchanged. |
| A8 | Explicit Admin cross-user management. | passed for tested project and individual operations | Admin selected Alice, read existing records, created an expendable project/two tasks, completed one and edited the other. Deleting the project preserved both tasks and their metadata in Inbox. Separate individual deletion of an expendable Alice task returned success and subsequent GET returned 404; original protected Alice records were unchanged. |
| A9 | Two IANA zones and actual foreground popup. | partial; Web passed | Deterministic timed fixture changes from Chicago Upcoming to Los Angeles Today, with the expected two-hour display difference. Date-only deadline stays unchanged. Same reminder displays 13:39 Chicago / 11:39 Los Angeles; actual Chicago popup is recorded under A3. Native two-zone observation requires an authenticated test session and remains pending. |
| A10 | Restart, persistence, observability and candidate CI/provenance. | partial; remaining acceptance and post-merge CodeQL pending | API revisions `0000001` (create-contract repair) and `0000002` (role-aware `/me`) are Healthy; the latter preserves existing identity, auth, network, resource, scale and environment controls apart from the image and private display-name setting. TaskHarbor Web revision `0000001` is latest/ready. Exact v4 passed three translated cold starts and owner-reported physical use. Native ARM64 execution failed during AVD setup and is explicitly waived for POC; no application result is inferred. All ten ordinary application/security checks passed on `3d9bb76`. Application-exported telemetry remains a documented gap; CodeQL is to be verified on `main` after merge. |

## Verification coverage
Functional, security, telemetry, structural and deployment results must be
recorded separately against the exact candidate revision. Local fixtures are
not live authentication or deployed acceptance. Mandatory scan findings of
Critical/High, unknown severity, or missing required evidence block dependent
operations. Manual cases must retain safe actor, input, expected/observed
effects and evidence without credentials, tokens, private mappings, sensitive
identities or personal data. Privacy-safe visuals of synthetic acceptance data
supplement these results; they do not replace functional checks. Large recordings
stay outside Git and are linked after upload to the authorized PR destination.
There is no AI/model evaluation in this application.

The baseline local results below apply to source
`0869680b539708e466f7b21463be318a7bd2dcbd`; initial hosted results apply to
`b22ffd7d25de4b55ee553d4a6a1b583183f21fa9`. The ten hosted checks also passed on
documentation-only head `b3b7a7a8fcbfbceaacfb66a18583049dc68d686d`.
Android repair checks are recorded separately and do not silently inherit
those baseline results. Automated fixtures are not live authentication.
The integrated Android candidate `9f1098a8d19552eb68560144621076b30a63872a`
subsequently passed all ten existing hosted checks:
[CI](https://github.com/ppenumatsa1/todo-mvp/actions/runs/51168715652) and
[candidate security](https://github.com/ppenumatsa1/todo-mvp/actions/runs/51168715107).
That result predates the task-create API repair described below.
The API repair source `a9b26f07b1d9022b5068ff9288b3493d70caa8f2` also passed
all ten existing checks:
[CI](https://github.com/ppenumatsa1/todo-mvp/actions/runs/51170658163) and
[candidate security](https://github.com/ppenumatsa1/todo-mvp/actions/runs/51170657882).
The separate ARM64 host diagnostic did not run: GitHub cancelled it without
assigning a runner, not because an application test failed.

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
| Telemetry | Existing Application Insights startup-failure capture | gap: no mobile exporter in the delivered client; query of existing workspace returned zero application rows, including zero Android rows, during the implementation/acceptance window |
| Telemetry | Privacy-safe deployed request/error observability | unverified; configuring an Application Insights connection string alone is not proof of exported application telemetry |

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
22,021,276 bytes. During live acceptance the owner reported that this delivered
APK installed successfully on the managed Android phone but crashed immediately
on launch before sign-in. This is owner-reported failure evidence, not an
emulator/logcat diagnosis. Native sign-in, reminder popups, editing and
cross-client journeys (A1, A3, A6 and A9) cannot pass on this artifact.
The phone cannot enable developer mode or USB debugging; changing corporate
compliance settings is neither requested nor required. An isolated Android
investigation owns exact-artifact emulator reproduction, logcat and a verified
release-launch fix. The original APK is retained; no replacement is approved
by compilation or static checks alone.

The mobile compatibility script and scoped overrides remediate the dependency
advisories found by the first OSV scan; the Semgrep finding from the first scan
was remediated in the web nginx configuration. These results apply only to the
candidate above.

### Repaired Android v2 (historical verification boundary)

The clean replacement release was built from
`ee86cb2cfd357299c66d3a691be6b422d3ea7065`, versionCode 2, using the original
signing certificate. Supported Expo autolinking search paths cover the locked
nested modules at both app-root and Gradle working-directory depths.
SDK-compatible `expo-build-properties` enables normal installation-time native
library extraction; no installed native library or JavaScript bundle was
manually patched. The tradeoff is additional installed storage.

The signed APK is 13,082,202 bytes, ARM64-only, SHA-256
`CBDDA113D981C0743D1FADDB2EFF2C833C5896A1FBA813C7D7A8B6891F23818E`.
Signature v2/v3 and the original certificate were verified; the actual DEX
contains the required Expo native module classes/provider, and the archive
contains the embedded 1,131,828-byte Hermes bundle with the public HTTPS build
settings. Framework native libraries are unchanged from the original release.
The original artifact is retained unchanged.

Same-key update and uninstall/fresh stock installation passed on the official
API 35 Google APIs x86_64 image advertising ARM64 through
`libndk_translation.so`. The installed APK hash matched the signed artifact.
Three independent cold launches between 14:45:53 and 14:49:51 CST each rendered
an enabled native Sign In button and retained the same foreground application
process for at least 72 seconds. Logcat showed Expo/JSI/Constants and the Hermes
main bundle initializing, no native/JavaScript fatal, and an empty crash buffer.
No manual library extraction was used for these replacement runs.

Repair-source checks passed: 13 mobile tests, types, lint, formatting, Android
JS export and Expo compatibility; clean native release build; pinned OSV over
all six inventories, Gitleaks and source/adapted-file SAST, with no findings.
Scanned adapted-file hashes matched the actual clean build.

**This is official ARM-translation evidence, not native ARM64 system-image
verification or actual phone acceptance.** At this historical v2 checkpoint,
the replacement was not marked download-ready while the then-requested native
ARM64 check was unmet. The final v4 physical-device result and approved POC
exception supersede that release boundary; the original observation is retained.
An independent, bounded feasibility probe on a free standard GitHub ARM macOS
runner uses only the official SDK/image; it adds no paid Azure resources and
does not establish application acceptance merely by booting Android.
The [first valid probe](https://github.com/ppenumatsa1/todo-mvp/actions/runs/51170645841)
waited from 15:10:02 to 15:25:03 CST, then was cancelled with zero executed
steps. GitHub reported that no hosted runner was acquired and identified
macOS ARM64 capacity constraints. This measured 15-minute-1-second interval
is runner waiting time, not build, boot, application execution or UAT.
It establishes neither success nor failure of software emulation on an ARM host.
Anonymous launch screenshots/video supplement the functional proof, not A6's
authenticated cross-client lifecycle.

### Final TaskHarbor v4 and role-aware rollout

The final exact signed v4 APK is `13,082,202` bytes, SHA-256
`68EAD06BC6490E48320E3E16F13E0270971F7A53FC31684FB8D896FBC3184CD0`,
package `com.todomvp.mobile`, versionCode 4, ARM64-only, target SDK 35, and
signed with the existing approved certificate. It was built from clean
committed source `2201d726f4b374bada827a09b3f61b6456ebd7bb`; the immutable
APK is retained outside Git. Its unchanged transfer-source hash was rechecked
at 17:42 CST on 2026-12-22. Three fresh-install cold starts on the official
Android 15/API 35 x86_64 image with ARM translation each rendered the anonymous
TaskHarbor sign-in UI and retained the same foreground process for at least 72
seconds. This is translated ARM execution, not a native ARM64 image. Separately,
the owner reports successful Alice sign-in and functional use on the physical
phone and explicitly accepts that exact-v4 verification for POC.

An unedited 12.9206-second, 540x1110 emulator recording shows HOME, cold launch,
and sustained anonymous sign-in UI. The owner-free sign-in tap opened Chrome;
cancel/back returned to the app with Sign In enabled. This verifies browser
launch and cancellation only, not credentials, MFA, callback, or the cause of
the earlier Brave return failure. Six fresh/sustained cold-launch screenshots,
logcat, crash buffer and machine-readable proof are retained with the APK
outside the repository. The final v4 anonymous screenshot is linked in the
existing evidence table. A6's cross-client recording is deferred to Prototype;
no anonymous recording substitutes for that workflow.

The role-aware API source `36456c6` is deployed as healthy revision
`todo-mvp-api--0000002`; its image changed alongside the private display-name
configuration only. Identity, authentication, network, registry, resources,
scaling and existing application environment were verified unchanged. TaskHarbor
Web source `ddbeb7d` is deployed as healthy/latest-ready revision
`todo-mvp-web--0000001`. In the live Alice Web profile, the current-user view
shows her tasks and no owner-switch control. In the live Admin profile, the
named-user control is present and defaults to “My tasks”; the option list was
not inspected because active Edge input interrupted the read. The API and
client tests cover server-supplied friendly names and reject object-ID fallback.

The exact APK was independently downloaded from its hidden draft staging asset
and verified by size/hash before native testing. Run
[51193923236](https://github.com/ppenumatsa1/todo-mvp/actions/runs/51193923236)
verified the staged APK, but its ARM64 job was cancelled after 15m 1s without
acquiring a runner and executed no emulator steps. Run
[51197210564](https://github.com/ppenumatsa1/todo-mvp/actions/runs/51197210564)
then acquired a `macos-26` ARM64 runner and passed exact-APK staging, but AVD
creation failed with `Package path is not valid. Valid system image paths are:
null`. It did not boot an emulator, install the APK or launch the app. This is
a test-infrastructure failure, not an observed APK failure. Native ARM64
system-image execution remains unverified, is explicitly not required for POC,
and is not being troubleshot or retried. The retained workflow is manual-only;
all ordinary application CI and candidate-security checks remain unchanged.

### Live MCP-discovered API response defect

Bob's real MCP `create_task` exposed an API contract violation: the task was
created, but the 201 response omitted unloaded nullable ORM fields, causing
strict MCP Task validation to report an error. Read-back and same-request
replay reconciled exactly one task; the mutation itself was not blindly
repeated with a new UUID. Old stored receipts retain their original response.

The focused repair refreshes the just-flushed task before response/receipt
serialization. A regression failed before that repair and passed afterward
against disposable PostgreSQL 17: all 14 required keys, six explicit nulls
for omitted optional values, defaults, byte-identical same-request replay,
one persisted task, and GET/POST equality. All ten API tests, format, lint
and mypy passed locally. All ten existing hosted application/security checks
passed on `a9b26f0`. The exact committed API image passed local startup as
non-root user 10001, was pushed to the existing registry, and was deployed by
immutable digest:
`sha256:ce0b9174df4fa2bd13b41b57832c4c3b6fbfff602f627919aa5831f49c75f0f0`.
At 15:31:07 CST, `todo-mvp-api--0000001` was both latest and latest-ready,
Healthy and active, serving 100% latest-revision traffic. Saved API identity,
configuration, environment, resources and scale settings compared unchanged;
PostgreSQL was Ready before deployment. Only the API image was rolled out;
the broader infrastructure preview was not applied, Web/MCP were not rebuilt,
and the private Bicep image parameter was updated to match.
Real Bob Inspector/OBO retesting then passed. A fresh request in Bob's own
synthetic project returned Success, valid against the output schema, with
all 14 required keys, five omitted optional values explicitly null, normal
priority, empty labels and completed false. The server recorded creation at
15:36:58.147339 CST. Immediate replay with the same request ID and body returned
the byte-identical result. List/search reconciled exactly one persisted task;
direct GET equalled the create response, including timestamps and nulls.
The old malformed receipt was neither replayed nor rewritten. MCP output
validation has not been weakened; this is an authenticated deployed write
and replay result, not an inference from endpoint health.

### Privacy-reviewed visual evidence

These are actual captures from the verification activities above. Media stays
outside the Git repository; only hosted references are committed. Synthetic
actor names are used, with no credentials, tokens, private owner IDs or
personal data. A screenshot does not establish an unobserved timing or
authorization result.

| Cases | Actual capture | Evidence |
| --- | --- | --- |
| A5 | Archived travel tasks and preserved metadata in History | [Web archived History](https://github.com/user-attachments/assets/c19d7f3e-fa6a-437e-9596-7d943f6e50fe) |
| A2, A5, A8 | Restored/renamed travel project, six active tasks, preserved active Inbox fixture after Admin project deletion | [Web active workspace](https://github.com/user-attachments/assets/542a4b90-4da8-4740-966a-36dcfdde388f) |
| A4, A8 | Completed fixture in Inbox with its completion, due/reminder, labels, priority and notes preserved | [Web completed preservation](https://github.com/user-attachments/assets/81fe4d49-998b-460f-9d77-1fb5fe2195d0) |
| A1, A10 (partial) | Exact repaired APK's sustained anonymous Sign In UI under official ARM translation | [Android anonymous startup](https://github.com/user-attachments/assets/f99c5113-5b68-4266-a56e-ecde80fad8b8) |
| A1, A10 (partial) | Authentic 13.0793-second HOME-to-cold-launch recording; no authenticated operations | [Android anonymous cold-launch video](https://github.com/user-attachments/assets/e6183f5f-e1b3-4566-bcce-9a761e12bf81) |
| A1, A10 | Exact signed TaskHarbor v4 at enabled anonymous Sign In, API 35 official ARM translation, 17:40:33 CST; supplements the separate owner-reported physical-device result | [Android v4 startup](https://github.com/user-attachments/assets/2c38561f-8bc4-46eb-a9f1-7ba016246b95) |
| A1 | Existing real delegated Inspector connection and discovered tools, reused without repeating authentication | [MCP connected tools](https://github.com/user-attachments/assets/c8f0189c-462d-458e-9e1a-2c05e42cd380) |
| A1, A2 | Schema-valid own-project result in real Inspector/OBO; private identifiers redacted | [MCP own-project read](https://github.com/user-attachments/assets/fe06f769-97e0-427e-94de-32056a36b042) |
| A7 | Real MCP generic foreign-owner deletion denied with HTTP 403; the capture used a synthetic placeholder owner, not Alice's private ID | [MCP explicit-owner denial](https://github.com/user-attachments/assets/a28b1194-d0be-4016-8107-cce8fad289bf) |
| A7 | Real MCP foreign direct-ID deletion without explicit owner denied with HTTP 404; synthetic identifiers redacted | [MCP direct-ID denial](https://github.com/user-attachments/assets/b57b031e-32c8-477e-b20f-847d323c981e) |
| A6 | Authenticated same-ID cross-client lifecycle | deferred to prototype by owner; not a current release gate |

## Summary and gaps
The stated Web coverage for A2 and A5 is complete. The cross-client A6 journey is
deferred to prototype by the owner; it is not a current release-acceptance gate.
Other remaining device/actor checks and evidence are listed below and tracked
in issue #2, not required before POC merge under the final owner instruction.
Coordinator owns deployment, acceptance evidence and merge coordination.

### Observed live evidence, 2026-12-22 (CST)

| Scope | Expected / observed effect | Result |
| --- | --- | --- |
| A1 service denials, 13:31:40 | API task/project requests without a bearer and task request with an invalid bearer returned 401; MCP without/with invalid bearer returned 401. API health returned 200. No delegated actor workflow is inferred from these checks. | passed |
| MCP discovery / Web origin, 13:31:40 | Advertised protected-resource metadata returned 200 with the exact deployed MCP resource and required scope. API CORS preflight returned 200 with the exact deployed Web origin. OAuth/OBO itself is not established by discovery. | passed |
| A1 Web, separate Alice/Bob Edge profiles | Both returned from Microsoft sign-in to the deployed workspace under the expected synthetic actor name. Alice's authorized project/task writes and subsequent refetch succeeded; no credential or browser-token extraction was used. Later Charlie/Admin results are recorded separately below. | passed for stated Web coverage only |
| A2 Web creation and refetch | Inspected an empty Alice workspace before creating two projects and five required synthetic tasks, avoiding blind fixture duplication. Saved notes, high/normal/low priorities, labels, two due-today dates, tomorrow's date, an undated task and yesterday's overdue date. After reload the same five tasks remained. | passed for stated creation/refetch coverage |
| A2 navigation | Today: three records including overdue. Upcoming: one tomorrow record. Inbox: zero while every task belonged to a project. Travel-project filter: five records. | passed |
| A3 Web move | Moved the undated task to the second project. Rendered destination changed; one copy and five total task records remained. | passed |
| A3 Web reminder | Target 13:39:53 CST; first observed 13:40:12.478 CST (19.478 seconds later). One actual in-app popup; polling 15 seconds and tolerance 20 seconds declared before the test. The first wait ended before the next poll; a fresh observation found the popup without repeating the write. | passed |
| A3 Web deduplication | Dismissed at 13:41:01.053 CST; at 13:41:19.072 CST there were zero repeated notices, five tasks and no reminder-error status. This is a bounded 18-second observation, not a closed/background delivery claim. | passed |
| A2 filters | After waiting for loaded results: text matched one record; high priority matched the two expected records; label matched one; an inclusive today-only date range matched two without the overdue/tomorrow records; second-project filter matched the moved task. An initial read during loading was discarded and not treated as an application failure. | passed |
| A9 Web local-day boundary | Separate synthetic timed Inbox fixture: 2026-12-23 00:30 Chicago versus 2026-12-22 22:30 Los Angeles (same 06:30 UTC instant). It appeared in Chicago Upcoming, not Los Angeles Upcoming, and in Los Angeles Today, not Chicago Today. Date-only tomorrow record remained 2026-12-23 in both zones. View restored to Chicago. | passed |
| A9 Web reminder display | The already-delivered reminder displayed 13:39 in Chicago and 11:39 in Los Angeles. The real popup and its tolerance are recorded above; no native result is inferred. | passed |
| A4 Web edit/complete/reopen, 13:53 | On the expendable timed Inbox fixture, edited title/notes/priority/labels, completed it, observed it leave the active list, found it in completed History/search with completion timestamp, then reopened it. High priority, edited notes/labels and original timed due value remained; completion metadata disappeared from the reopened row. Six active Alice tasks remained. Deletion and reminder suppression were not part of this checkpoint. | passed for stated operations |
| A7 Bob Web owner boundary | Empty Bob workspace was inspected first. Created/read one owned project/task. A foreign-owner selection was rejected with "Admin role required" and zero tasks/projects shown. Returning to own owner context restored Bob's one project/task without errors. Fresh Alice refetch still showed her two projects and six tasks, with no Bob fixture. This is not a direct-ID mutation or Charlie/MCP test. | passed for stated UI coverage |
| A1 / A7 Charlie Web owner boundary | Claimed the already-authenticated Charlie tab without changing identity. Created/read one owned project/task. Foreign-owner selection was rejected with "Admin role required" and zero tasks/projects shown; returning to own scope restored Charlie's records. Direct-ID foreign get/update/delete and foreign listing denials also passed in Inspector; the protected Alice dataset remained unchanged. | passed for stated UI and tool coverage |
| A1 / A8 Admin explicit-owner operations | Verified signed-in Admin and explicit Alice scope. Admin read existing data, created an expendable project/two tasks, completed one, edited the other, and deleted the expendable project; Alice independently refetched both Inbox tasks with completion and metadata preserved. A separate expendable Alice task deletion returned success and subsequent GET returned 404. Original protected Alice records were unchanged. | passed for stated project and individual operations |
| TaskHarbor role-aware owner context, 16:49-17:01 | API `/me` role-aware build deployed healthy as `todo-mvp-api--0000002`; the only observed config differences were the candidate image and private display-name mapping. Web source `ddbeb7d` deployed healthy/latest-ready as `todo-mvp-web--0000001`, and the public document returned HTTP 200 with the TaskHarbor title. Refreshed Alice session showed her own tasks with no owner control; Admin session showed the named-user selector defaulted to “My tasks.” Active Edge input interrupted inspection of the Admin option list, so individual displayed names were not independently asserted in this session. API/client tests validate named choices and reject ID fallback. | deployed; Alice default and Admin default observed |
| A4 completed reminder suppression | Alice's tab was activated and the completed fixture observed in History at 14:02:57.848 CST, before its 14:04:28 CST reminder. At 14:04:17.659 there was no matching notice; a continuous wait for a matching notice timed out through target plus 20 seconds. At 14:05:58.411 the completed row remained visible, matching notice count was zero and no reminder-error status was present. A timeout here is the expected negative observation, not an application crash. | passed for completed-task suppression |
| A4 deleted reminder suppression, 16:12-16:19 | Admin deleted only the expendable Alice acceptance task at 16:12:38.743 CST; API GET returned 404 and the row was absent in the database. The positive-control reminder appeared at 16:18:25.539, target +10.5 seconds and inside the 20-second tolerance. No popup for the deleted task appeared through target +53 seconds; no reminder-check error appeared. Polling was observed in two intervals with one explicit 10.3-second gap, so this is bracketed UI evidence, not continuous monitoring. | passed for the observed deletion-suppression interval |
| A2 / A4 Web checkpoint, 14:36 | Renamed the existing travel project through the browser's real rename prompt. All four associated task rows and navigation changed to the new project name; the moved Personal task stayed unchanged. Cancelled an unsaved reminder-input automation attempt without persisting it, then confirmed deletion of only the expendable boundary fixture. The row disappeared and six active Alice tasks remained. No deleted-reminder suppression result is inferred from this unscheduled deletion. | passed for rename and individual deletion |
| A5 Web archive/restore | Archived Brazil Vacation 2027 through its real confirmation. All tasks fell from six to the two unrelated active records; History showed all four archived travel tasks and the already-completed Admin fixture with metadata retained. Restoring the project returned the same four travel tasks; Personal and the other active fixture stayed unchanged. [Actual archived History screenshot](https://github.com/user-attachments/assets/c19d7f3e-fa6a-437e-9596-7d943f6e50fe). | passed for archive/restore |
| A5 / A8 Admin project deletion and Alice refetch | In explicit Alice owner scope, Admin confirmed deletion of only Admin acceptance expendable. Project count fell from three to two. Alice independently refetched six active tasks: the edited active fixture now belonged to Inbox with notes/labels/priority/due/reminder intact. Alice History independently showed the completed fixture now in Inbox with its original notes/labels/high priority/date/reminder/completion time. Both other projects and all travel/Personal records remained intact. | passed for project deletion and metadata preservation |
| Inspector/OBO, approximately 14:50-14:51 | The unchanged Inspector 0.17.2 Direct OAuth flow for Bob succeeded after adding the exact protected-resource HTTPS URL as a second identifier URI on the same existing MCP app. The original api:// URI, scopes, roles, grants, redirects, audience and v2 setting were preserved; no policy exception, new app, secret or domain was added. OAuth reported success, the session connected, 19 tools were listed, and list_projects returned Bob's one expected synthetic project through real MCP validation/OBO/API delegated access. No browser token extraction or facade/shim was used in this accepted flow. | passed for delegated connection and own-project read |
| Bob MCP authorization and owned operations | Real Inspector/OBO calls rejected Alice-owner project/task listings and creations with 403; Alice direct-ID project/task reads and empty task updates returned 404 without explicit owner and 403 with Alice owner. Creating a task in Alice's project or moving Bob's task into it returned 404. Alice's protected rows/counts stayed unchanged. Bob's own task read/edit/complete/reopen, reminder set/clear, archive/restore visibility and reminder suppression, move to Inbox/back, project rename and selected filters passed. Bob and Charlie foreign direct-ID read/update/delete denials and Charlie foreign listing denial also passed; a stale expired Bob access token was discarded and not counted as authorization evidence. | passed for stated owned and cross-owner coverage |
| Live MCP create / API contract | Bob's original synthetic task persisted once, but strict MCP output validation rejected omitted nullable fields; replay reproduced the error without duplication. After the ORM refresh repair, a fresh real Inspector/OBO create returned a schema-valid 14-key Task at server time 15:36:58.147339 CST. Exact same-request replay was byte-identical; list/search found one task and direct GET equalled the create result. Old malformed receipt was not reused or rewritten. | defect fixed; deployed create/replay verified |
| Android diagnostic handoff | Embedded-Hermes fatal "Cannot find native module 'ExpoAsset'" was reproduced before UI/auth, with other required Expo modules missing from the native inventory. Reaching that original-app diagnostic required extracting its unchanged libraries inside a disposable emulator to bypass a separate translation/SoLoader issue; that diagnostic was not stock-install acceptance. The repaired release's separate unmodified stock-install results are recorded above. No phone stack trace is claimed. | original release defect identified; repaired translation launches passed |
| Native ARM64 emulator feasibility | Two separate free macOS ARM attempts each waited 15m 1s without acquiring a runner and executed no emulator steps. Run 51197210564 acquired a `macos-26` ARM64 runner and staged the exact APK, but AVD creation failed with `Package path is not valid. Valid system image paths are: null`, before boot/install/launch. ARM translation on Windows is a separate context. Owner explicitly removed native ARM64 system-image execution from POC acceptance; diagnostic is manual-only, with no retry. | infrastructure failure retained; POC exception approved |
| A1 Android install/startup | Original phone installation crashed before UI, as reported by the owner. Exact signed v4 passed three translated cold launches; Chrome launch/cancel returned to the anonymous app. The owner subsequently reported Alice sign-in and functional use of the exact latest v4 on the phone, and explicitly accepted that verification for POC. No phone logcat or phone-side instrumented hash is claimed. | repaired v4 physical-device use accepted by owner |
| Remaining native functional coverage, 17:40:33 | Installed v4 hash independently matches the transfer-source SHA-256. Existing API 35 ARM-translated emulator shows anonymous TaskHarbor and enabled Sign In, not an authenticated workspace. Therefore reminders, two-zone behavior and authenticated task operations were not executed in this check. | actual native functional observations still pending |
| Application Insights capture | Existing workspace queried over 2026-12-22 16:00 UTC through query time: AppExceptions, AppEvents, AppRequests, AppTraces, AppPageViews and AppBrowserTimings together returned TotalRows=0, AndroidRows=0. Delivered mobile dependencies/startup contain no Application Insights or crash exporter. Existing telemetry did not provide the phone crash stack; zero telemetry is not evidence of healthy startup. | no crash evidence captured |

Known gaps:
- CodeQL has no configured language and cannot be configured until the default
  branch contains source, so its coverage of the candidate is unverified.
- Real Web sign-in is observed for Alice, Bob, Charlie and Admin in isolated
  profiles. Bob's real Inspector connection and on-behalf-of API read passed.
  Exact v4 physical-phone Alice sign-in/functionality is accepted by the owner;
  Android reminders and two-zone observations remain pending a legitimate test
  session. Native ARM64 system-image execution is waived for POC, not passed.
  The cross-client lifecycle and video are deferred to Prototype and are not
  current release blockers; original failures and limited observations remain
  visible above.
  The confirmation header and request ID are caller assertions, not proof of
  human intent.
- The existing Application Insights configuration did not capture the native
  startup failure; privacy-safe deployed application telemetry remains a gap.
- The npm lockfiles resolve through a public Microsoft package feed with pinned
  integrity hashes; regenerate them against the default registry from an
  unrestricted network if that feed becomes unavailable.
- The mobile compatibility script modifies installed dependency files. It is
  fail-closed and scanned, but must be reevaluated when Expo or Metro change.

## Delivery timings and classification

| Classification | Measured observation | Interpretation |
| --- | --- | --- |
| Implementation wall clock | 10:04:57-13:03:10 CST, 2026-12-22: 2h 58m 13s; handoff at 13:04:42 | Includes integration and waiting; not a measured active-coding duration. |
| Live acceptance/integration span | Resumed at 13:26 CST; owner approved closing the POC with backlog at 18:24 CST | This 4h 58m span includes rework, waiting and coordination, not measured active work or genuine UAT. |
| Integration/rework | Original missing Expo native modules; real Entra/Inspector resource-URI interoperability; strict create/replay response-contract repair; current-user/Admin UX integration | Observed engineering rework, with no independently measured exclusive total. |
| Clean signed native build | Final v4 Gradle build: 15m 50s, completed at 16:39:56 CST | Build time, not UAT or ARM-runner queue time. |
| Waiting | Two separate ARM-host attempts each waited 15m 1s with zero emulator execution | Infrastructure waiting, not application testing; intervals are not added to overlapping work. |
| Genuine physical-device UAT | Owner reports exact v4 Alice sign-in and functional use | Successful owner verification; start/end times and detailed feature durations were not supplied. |
| Final POC scope decision | 17:35 CST, 2026-12-22 | Native ARM64 gate removed; A6/video deferred; remaining criteria unchanged; merge already authorized conditionally. |
| Final backlog/merge instruction | 18:24 CST, 2026-12-22 | All remaining observations moved to issue #2; merge explicitly authorized without another confirmation. Actual merge time is recorded by PR #1 metadata. |

Exclusive active implementation, integration, UAT and total waiting durations
were not tracked and are not invented. Screenshots reuse actual acceptance
activities, remain outside Git, and do not replace functional results.
