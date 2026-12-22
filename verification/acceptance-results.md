# Acceptance matrix and results

## Run context
- Profile: POC; candidate source revision for the recorded local checks and release APK: `0869680b539708e466f7b21463be318a7bd2dcbd`. Later commits change only documentation, repository attributes and the CI runner and Semgrep invocation; application, infrastructure and dependency files are unchanged. Its server, web, infrastructure, script and contract files are identical to `e545c15fd23d0c2d4363a603bcf47e2e0c9a7fd1`, the revision the coordinator built and deployed. Observed deployed image digests are recorded by the coordinator outside Git and are unverified here.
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
| A1 | Real delegated sign-in and token denial. | failed on Android startup; Web sign-ins verified | Alice, Bob, Charlie and Admin are signed in through separate Edge profiles. Charlie's owned writes and Admin's explicit Alice-owner reads/writes were verified. Owner reports the delivered APK installed but crashes immediately before native sign-in. Inspector flow remains pending. Missing/invalid bearer denials passed for API and MCP. |
| A2 | Project/task data and date views. | partial | Alice created two projects and five synthetic tasks with notes, priorities, labels and date-only/undated deadlines. Today returned the two due-today tasks plus the overdue task; Upcoming returned tomorrow's task. Text, priority, label, date and project filters passed after awaiting loaded results. Reload preserved the data; a separate timed Inbox fixture also passed. Project rename remains pending. |
| A3 | Web and native foreground reminders and task move. | partial; native blocked | Actual Web popup first observed 19.478 seconds after its two-minute target, within the predeclared 20-second tolerance. Move to the second project retained one task and five total records. No repeated popup during the 18-second observation after dismissal. Native reminder cannot run until startup is fixed. |
| A4 | Edit/complete/reopen/delete and reminder suppression. | partial | Edited the expendable timed Inbox fixture, completed it, found it through History/search/completed filtering, and reopened it. Notes, labels, priority and due time persisted. A completed Alice-owned fixture's reminder remained suppressed past its deadline plus polling tolerance. Individual deletion and deleted-task reminder suppression remain pending. |
| A5 | Archive/unarchive/delete with all metadata preserved. | unverified | Deployed workflow not tested. |
| A6 | MCP create to native edit to web completion and MCP read. | blocked on native startup | Real OBO and cross-client journey not tested. No responsive Web substitution for native editing. |
| A7 | Cross-user access denial. | partial | Bob and Charlie each created/read their own synthetic project/task. Selecting Alice as explicit owner returned "Admin role required" with zero tasks/projects exposed; resetting owner restored each actor's own data. Direct-ID API/tool negatives remain pending. |
| A8 | Explicit Admin cross-user management. | partial | Admin explicitly selected Alice, read her existing records, created one expendable project and two tasks, completed one and edited the other. Alice's own refetch independently observed both records and the Admin edit. Native project/task deletion confirmations and subsequent preservation checks remain pending. |
| A9 | Two IANA zones and actual foreground popup. | partial; Web passed | Deterministic timed fixture changes from Chicago Upcoming to Los Angeles Today, with the expected two-hour display difference. Date-only deadline stays unchanged. Same reminder displays 13:39 Chicago / 11:39 Los Angeles; actual Chicago popup is recorded under A3. Native coverage is pending startup repair. |
| A10 | Restart, persistence, observability and candidate CI/provenance. | partial | Alice's five tasks and two projects persisted across Web reload; deployed API health and both protected services responded. Final implementation CI/security passed on the recorded head. Native restart, complete provenance reconciliation and deployed telemetry remain pending. |

## Verification coverage
Functional, security, telemetry, structural and deployment results must be
recorded separately against the exact candidate revision. Local fixtures are
not live authentication or deployed acceptance. Mandatory scan findings of
Critical/High, unknown severity, or missing required evidence block dependent
operations. Manual cases must retain safe actor, input, expected/observed
effects and evidence without tokens, private mappings, screenshots or task data.
There is no AI/model evaluation in this application.

Local results for candidate source commit `0869680b539708e466f7b21463be318a7bd2dcbd`
and hosted results for pull-request head `b22ffd7d25de4b55ee553d4a6a1b583183f21fa9`
are below. The subsequent local edit records acceptance evidence only. They are synthetic and not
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

## Summary and gaps
No complete A1-A10 case is declared passed yet. The live Web and service
subchecks below passed; remaining client/actor combinations and unexercised
operations are explicitly pending. Coordinator owns real deployment,
device/actor testing, evidence and final merge coordination. PR #1 remains draft.

### Observed live evidence, 2026-12-22 (CST)

| Scope | Expected / observed effect | Result |
| --- | --- | --- |
| A1 service denials, 13:31:40 | API task/project requests without a bearer and task request with an invalid bearer returned 401; MCP without/with invalid bearer returned 401. API health returned 200. No delegated actor workflow is inferred from these checks. | passed |
| MCP discovery / Web origin, 13:31:40 | Advertised protected-resource metadata returned 200 with the exact deployed MCP resource and required scope. API CORS preflight returned 200 with the exact deployed Web origin. OAuth/OBO itself is not established by discovery. | passed |
| A1 Web, separate Alice/Bob Edge profiles | Both returned from Microsoft sign-in to the deployed workspace under the expected synthetic actor name. Alice's authorized project/task writes and subsequent refetch succeeded; no credential or browser-token extraction was used. Admin requires interactive account selection; Charlie is not yet exercised. | passed for stated Web coverage only |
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
| Android diagnostic handoff | Android investigator reports embedded-Hermes fatal "Cannot find native module 'ExpoAsset'" before UI/auth, with other expected native Expo modules absent from the autolinked inventory. This was reached using the unchanged original APK plus manual extraction of its unchanged ARM64 libraries inside a disposable emulator to bypass a separate translation/SoLoader failure. It is diagnostic evidence, NOT stock-install launch acceptance or a verified phone-crash fix. Supported linking repair and normal release cold-launch verification remain in progress. | startup fatal identified; fix unverified |
| A1 Android install/startup | Owner reports installation succeeded, followed by immediate app crash on launch. The emulator diagnostic above now exposes a missing native Expo module. Root-cause repair and normal release cold-launch verification remain pending. | failed, owner-reported; diagnostic narrowed |
| Application Insights capture | Existing workspace queried over 2026-12-22 16:00 UTC through query time: AppExceptions, AppEvents, AppRequests, AppTraces, AppPageViews and AppBrowserTimings together returned TotalRows=0, AndroidRows=0. Delivered mobile dependencies/startup contain no Application Insights or crash exporter. Existing telemetry did not provide the phone crash stack; zero telemetry is not evidence of healthy startup. | no crash evidence captured |

Known gaps:
- CodeQL has no configured language and cannot be configured until the default
  branch contains source, so its coverage of the candidate is unverified.
- Real Web sign-in is observed for Alice, Bob, Charlie and Admin in isolated
  profiles. The on-behalf-of exchange, MCP Inspector connection and successful
  native execution remain unverified; the owner's native startup failure and
  the investigator's diagnostic limitation are recorded above.
  The confirmation header and request ID are caller assertions, not proof of
  human intent.
- Deployed runtime behavior, including access to the mounted MCP certificate by
  the non-root user, is outside this record.
- The npm lockfiles resolve through a public Microsoft package feed with pinned
  integrity hashes; regenerate them against the default registry from an
  unrestricted network if that feed becomes unavailable.
- The mobile compatibility script modifies installed dependency files. It is
  fail-closed and scanned, but must be reevaluated when Expo or Metro change.
