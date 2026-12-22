# Acceptance matrix and results

## Run context
- Profile: POC. Original application/release source: `0869680b539708e466f7b21463be318a7bd2dcbd`. Its server, web, infrastructure, script and contract files are identical to baseline deployed revision `e545c15fd23d0c2d4363a603bcf47e2e0c9a7fd1`; documentation/CI follow-ups through `b3b7a7a8fcbfbceaacfb66a18583049dc68d686d` did not change those runtime files. Web and MCP retain that baseline; the API task-create repair is deployed from `a9b26f07b1d9022b5068ff9288b3493d70caa8f2`, as recorded below. Android replacement source is the isolated repair revision `ee86cb2cfd357299c66d3a691be6b422d3ea7065`, with separate verification below. Private configuration remains outside Git.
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
  recreating or deleting them blindly. Live acceptance is not complete.
- Evidence links: [draft PR #1](https://github.com/ppenumatsa1/todo-mvp/pull/1),
  [final implementation CI](https://github.com/ppenumatsa1/todo-mvp/actions/runs/51143528880),
  [candidate security](https://github.com/ppenumatsa1/todo-mvp/actions/runs/51143529005),
  and [device installation instructions](../docs/operations-runbook.md#android-release-apk-for-device-acceptance).

## Requirement and case matrix
| Case | Expected result | Result | Observation / evidence |
| --- | --- | --- | --- |
| A1 | Real delegated sign-in and token denial. | partial; original Android startup failed | Alice, Bob, Charlie and Admin signed in through separate Edge profiles. Bob also completed Inspector Direct OAuth, MCP validation, real OBO and an API-backed own-project read. Missing/invalid bearer denials passed for API and MCP. The original APK crashed before sign-in; repaired v2 reaches anonymous Sign In under official ARM translation, not yet on a native ARM64 system image or the owner's phone. |
| A2 | Project/task data and date views. | passed for Web coverage | Alice created two projects and five synthetic tasks with notes, priorities, labels and date-only/undated deadlines. Today returned the two due-today tasks plus the overdue task; Upcoming returned tomorrow's task. Text, priority, label, date and project filters passed after awaiting loaded results. Reload preserved the data; a separate timed Inbox fixture also passed. Renamed the travel project to Brazil Vacation 2027; all four remaining travel tasks displayed the new name and the moved Personal task stayed unchanged. |
| A3 | Web and native foreground reminders and task move. | partial; native blocked | Actual Web popup first observed 19.478 seconds after its two-minute target, within the predeclared 20-second tolerance. Move to the second project retained one task and five total records. No repeated popup during the 18-second observation after dismissal. Native reminder cannot run until startup is fixed. |
| A4 | Edit/complete/reopen/delete and reminder suppression. | partial | Edited the expendable timed Inbox fixture, completed it, found it through History/search/completed filtering, and reopened it. Notes, labels, priority and due time persisted. Deleted only that fixture after its native browser confirmation; it disappeared and active task count fell from seven to six. A completed Alice-owned fixture's reminder remained suppressed past its deadline plus polling tolerance. Deleted-task reminder suppression remains pending. |
| A5 | Archive/unarchive/delete with all metadata preserved. | passed for stated Web coverage | Archiving the travel project hid its four active tasks from All tasks and preserved them with metadata in History. Restoring it returned those four tasks unchanged. Admin deleted the separate expendable project; its active and completed tasks both became Inbox items with notes, labels, priority, due/reminder and completion metadata preserved, independently refetched by Alice. |
| A6 | MCP create to native edit to web completion and MCP read. | pending native authenticated execution | Bob's real Inspector/OBO API read now passes. The same-ID MCP-create/native-edit/Web-complete/MCP-read journey has not run. No responsive Web substitution for native editing. |
| A7 | Cross-user access denial. | partial | Bob and Charlie each created/read their own synthetic project/task. Selecting Alice as explicit owner in Web returned "Admin role required" with zero tasks/projects exposed; resetting owner restored each actor's own data. Bob's real Inspector/OBO calls also rejected Alice-owner listing/creation, direct-ID project/task reads, empty task updates and cross-owner project association/move. Alice's protected rows/counts were unchanged. Charlie direct-ID/tool coverage and safe expendable-fixture delete denials remain pending. |
| A8 | Explicit Admin cross-user management. | partial | Admin explicitly selected Alice, read existing records, created an expendable project/two tasks, completed one and edited the other. Admin then deleted that project; Alice independently refetched both preserved tasks now in Inbox, including unchanged completion metadata. Admin individual task deletion remains pending. |
| A9 | Two IANA zones and actual foreground popup. | partial; Web passed | Deterministic timed fixture changes from Chicago Upcoming to Los Angeles Today, with the expected two-hour display difference. Date-only deadline stays unchanged. Same reminder displays 13:39 Chicago / 11:39 Los Angeles; actual Chicago popup is recorded under A3. Native coverage is pending startup repair. |
| A10 | Restart, persistence, observability and candidate CI/provenance. | partial | Web reload and post-mutation refetch preserved the synthetic records. Deployed API health and authenticated MCP/OBO/API access passed. API repair revision `todo-mvp-api--0000001` is Healthy, active and serves 100% latest-revision traffic, with all saved non-image controls unchanged. The ten existing application/security checks passed on its source `a9b26f0`. The exact repaired APK survived three stock-install cold launches under ARM translation, each for at least 72 seconds. Native ARM64/phone proof, final acceptance and deployed application telemetry remain pending. |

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

### Repaired Android release, native ARM64 proof still outstanding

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
verification or actual phone acceptance.** The replacement is not marked
download-ready while the specifically requested native ARM64 check is unmet.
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
| A6 | Authenticated same-ID cross-client lifecycle | pending; the anonymous launch video above does not satisfy A6 |

## Summary and gaps
The stated Web coverage for A2 and A5 is complete. The other live Web and service
subchecks below passed; remaining client/actor combinations and unexercised
operations are explicitly pending. Coordinator owns real deployment,
device/actor testing, evidence and final merge coordination. PR #1 remains draft.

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
| A1 / A7 Charlie Web owner boundary | Claimed the already-authenticated Charlie tab without changing identity. Created/read one owned project/task. Foreign-owner selection was rejected with "Admin role required" and zero tasks/projects shown; returning to own scope restored Charlie's records. | passed for stated UI coverage |
| A1 / A8 Admin explicit-owner operations | Verified actual signed-in Admin and successful selection of Alice's explicit owner scope. Admin read existing data, created one expendable project and two tasks, completed one and edited the other's title, notes, labels and priority. Alice's own authenticated refetch saw the new project, active task/edit and completed task in History. Seven active tasks plus one completed task were then present for Alice. | passed for read/create/update/complete coverage only |
| A4 completed reminder suppression | Alice's tab was activated and the completed fixture observed in History at 14:02:57.848 CST, before its 14:04:28 CST reminder. At 14:04:17.659 there was no matching notice; a continuous wait for a matching notice timed out through target plus 20 seconds. At 14:05:58.411 the completed row remained visible, matching notice count was zero and no reminder-error status was present. A timeout here is the expected negative observation, not an application crash. | passed for completed-task suppression |
| A2 / A4 Web checkpoint, 14:36 | Renamed the existing travel project through the browser's real rename prompt. All four associated task rows and navigation changed to the new project name; the moved Personal task stayed unchanged. Cancelled an unsaved reminder-input automation attempt without persisting it, then confirmed deletion of only the expendable boundary fixture. The row disappeared and six active Alice tasks remained. No deleted-reminder suppression result is inferred from this unscheduled deletion. | passed for rename and individual deletion |
| A5 Web archive/restore | Archived Brazil Vacation 2027 through its real confirmation. All tasks fell from six to the two unrelated active records; History showed all four archived travel tasks and the already-completed Admin fixture with metadata retained. Restoring the project returned the same four travel tasks; Personal and the other active fixture stayed unchanged. [Actual archived History screenshot](https://github.com/user-attachments/assets/c19d7f3e-fa6a-437e-9596-7d943f6e50fe). | passed for archive/restore |
| A5 / A8 Admin project deletion and Alice refetch | In explicit Alice owner scope, Admin confirmed deletion of only Admin acceptance expendable. Project count fell from three to two. Alice independently refetched six active tasks: the edited active fixture now belonged to Inbox with notes/labels/priority/due/reminder intact. Alice History independently showed the completed fixture now in Inbox with its original notes/labels/high priority/date/reminder/completion time. Both other projects and all travel/Personal records remained intact. | passed for project deletion and metadata preservation |
| Inspector/OBO, approximately 14:50-14:51 | The unchanged Inspector 0.17.2 Direct OAuth flow for Bob succeeded after adding the exact protected-resource HTTPS URL as a second identifier URI on the same existing MCP app. The original api:// URI, scopes, roles, grants, redirects, audience and v2 setting were preserved; no policy exception, new app, secret or domain was added. OAuth reported success, the session connected, 19 tools were listed, and list_projects returned Bob's one expected synthetic project through real MCP validation/OBO/API delegated access. No browser token extraction or facade/shim was used in this accepted flow. | passed for delegated connection and own-project read |
| Bob MCP authorization and owned operations | Real Inspector/OBO calls rejected Alice-owner project/task listings and creations with 403; Alice direct-ID project/task reads and empty task updates returned 404 without explicit owner and 403 with Alice owner. Creating a task in Alice's project or moving Bob's task into it returned 404. Alice's two projects/seven tasks and protected-row digest were unchanged. Bob's own task read/edit/complete/reopen, reminder set/clear, archive/restore visibility and reminder suppression, move to Inbox/back, project rename and selected filters passed. Reported interval estimates are not treated as measured durations. Foreign-fixture delete and Charlie tool coverage remain pending. | passed for stated Bob coverage |
| Live MCP create / API contract | Bob's original synthetic task persisted once, but strict MCP output validation rejected omitted nullable fields; replay reproduced the error without duplication. After the ORM refresh repair, a fresh real Inspector/OBO create returned a schema-valid 14-key Task at server time 15:36:58.147339 CST. Exact same-request replay was byte-identical; list/search found one task and direct GET equalled the create result. Old malformed receipt was not reused or rewritten. | defect fixed; deployed create/replay verified |
| Android diagnostic handoff | Embedded-Hermes fatal "Cannot find native module 'ExpoAsset'" was reproduced before UI/auth, with other required Expo modules missing from the native inventory. Reaching that original-app diagnostic required extracting its unchanged libraries inside a disposable emulator to bypass a separate translation/SoLoader issue; that diagnostic was not stock-install acceptance. The repaired release's separate unmodified stock-install results are recorded above. No phone stack trace is claimed. | original release defect identified; repaired translation launches passed |
| Native ARM64 emulator feasibility | Official emulator 37.3.10 with an official ARM64 image rejects launch on this Intel x86_64 Windows host, including with acceleration disabled: "Avd's CPU Architecture 'arm64' is not supported by the QEMU2 emulator on x86_64 host. System image must match the host architecture." Stock ARM-translation installation is a separate context and cannot satisfy or be relabeled as native ARM64 system-image verification. Clean replacement build and correctly labeled stock-install proof continue independently. | native ARM64 execution unavailable on this host |
| A1 Android install/startup | Original phone installation succeeded then immediately crashed, as reported by the owner. The clean, same-key v2 replacement passed exact-artifact stock installation and three sustained cold launches to anonymous Sign In under official API 35 ARM translation. Native ARM64 system-image and actual managed-phone sign-in remain unverified. | original failed; replacement partially verified |
| Application Insights capture | Existing workspace queried over 2026-12-22 16:00 UTC through query time: AppExceptions, AppEvents, AppRequests, AppTraces, AppPageViews and AppBrowserTimings together returned TotalRows=0, AndroidRows=0. Delivered mobile dependencies/startup contain no Application Insights or crash exporter. Existing telemetry did not provide the phone crash stack; zero telemetry is not evidence of healthy startup. | no crash evidence captured |

Known gaps:
- CodeQL has no configured language and cannot be configured until the default
  branch contains source, so its coverage of the candidate is unverified.
- Real Web sign-in is observed for Alice, Bob, Charlie and Admin in isolated
  profiles. Bob's real Inspector connection and on-behalf-of API read passed.
  Native ARM64/phone sign-in and the exact cross-client lifecycle remain
  unverified; the original failure and precisely limited replacement launch
  evidence are recorded above.
  The confirmation header and request ID are caller assertions, not proof of
  human intent.
- The existing Application Insights configuration did not capture the native
  startup failure; privacy-safe deployed application telemetry remains a gap.
- The npm lockfiles resolve through a public Microsoft package feed with pinned
  integrity hashes; regenerate them against the default registry from an
  unrestricted network if that feed becomes unavailable.
- The mobile compatibility script modifies installed dependency files. It is
  fail-closed and scanned, but must be reevaluated when Expo or Metro change.
