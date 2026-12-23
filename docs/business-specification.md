# Business specification

## Context and scope
Phase One delivers a standalone, synthetic, task-management POC for three
existing users and an explicitly authorized administrator. The approved
December 22, 2026 specification is the source of F1-F10 and A1-A10. Web,
native Android development build, and the MCP Inspector use the same REST
source of truth. No new users, LLM, Foundry, push notifications, sharing,
recurrence, or store publishing are in scope. The 2-3 hour target does not
waive any required check.

## Core workflow and user journey
An authenticated user creates projects and tasks, uses Inbox, Today, Upcoming
and Projects, searches or filters, completes and reopens tasks, and receives
foreground reminders. Projects may be archived, restored or deleted after
confirmation. See [technical design](technical-design.md).

## Actors and rules
| Actor | Rule |
| --- | --- |
| Existing user | May access only their own records. |
| Administrator | May explicitly select another owner; all effects stay bound to that owner. |
| MCP Inspector | Delegated user access only; no direct database access. |

## Functional requirements
| ID | Requirement |
| --- | --- |
| F1 | Inbox for unfiled tasks; Today for overdue and due-today; Upcoming for future dates; Projects for grouping; history and undated tasks remain reachable. |
| F2 | Create, read, list, edit, delete, complete and reopen tasks; title required, with optional description, due date/time, priority, labels and reminder. |
| F3 | Create, list, read, rename, archive, unarchive and delete user-owned projects; move tasks between projects and Inbox. |
| F4 | Archive preserves records. Project deletion unfiles all its tasks including completed tasks and preserves their remaining metadata; confirm destructive operations. |
| F5 | Search/filter by project, text, date, priority, labels and completion; history includes completed tasks and incomplete archived-project tasks. Highlight overdue tasks. |
| F6 | Set, edit or clear reminders; visible in-app foreground popups only, with session deduplication and suppression for completed, deleted or archived-project tasks. |
| F7 | Preserve date-only dates; store timed due dates/reminders as aware instants; use selected or device IANA zone for local-date views. |
| F8 | Original, modern, accessible quick-add, navigation, detail and editing for web and native mobile. |
| F9 | Existing users manage only their own data. Explicitly authorized Admin cross-user actions identify the target owner and preserve that owner's boundaries. |
| F10 | Web, mobile and MCP share operations and semantics through authoritative REST; refresh is sufficient, no real-time sync or embedded LLM. |

## Core acceptance
| Case | Expected outcome |
| --- | --- |
| A1 | Real actors authenticate through applicable clients; invalid/absent tokens are rejected. |
| A2 | Project and task creation, edit, date, and Inbox/Today/Upcoming membership match authoritative data. |
| A3 | Foreground web and native reminders appear within the 20-second healthy-client tolerance; task move has one effect. |
| A4 | Edit, complete, reopen, delete and history/search behave consistently; ineligible reminders are suppressed. |
| A5 | Archive preserves records, hides tasks from active views/reminders, and exposes incomplete archived tasks in history; unarchive restores eligibility. Deletion unfiles every task without changing metadata. |
| A6 | MCP create, native edit, web complete and MCP read retain the same owner and task ID. |
| A7 | Cross-user reads and writes are denied without disclosure or protected effect. |
| A8 | Authorized explicit Admin actions affect only the targeted owner; ordinary users are denied. |
| A9 | Two IANA zones and day/DST boundaries preserve date-only dates and aware instants; observe a real foreground popup. |
| A10 | Restart/refetch, deployed health, persistence, observability and applicable CI/provenance checks are observed. |

## Essential denial and recovery cases
Invalid or missing credentials, wrong audience/tenant/client/scope, and
unauthorized cross-owner or cross-owner project association must not disclose
or mutate protected data. Treat ambiguous infrastructure writes as unknown:
read back actual state before any retry.

## Quality and AI acceptance
Poll only in active foreground sessions every 15 seconds; healthy active
delivery tolerance is 20 seconds. Closed/background/push delivery is not
promised. Required security scans and tests are distinct from live acceptance.
No model/agent behavior is present, so AI evaluations do not apply.

## Non-goals and open decisions
Phase Two features and external client onboarding are deferred. Real device
availability, deployed identity flows, and actual cloud allocation require
separate observation, not an assumption.
