# Phase One API contract

All endpoints except `GET /health` require a delegated bearer token for the Task API.
JSON dates are ISO 8601 date-only strings; timestamps are timezone-aware RFC 3339
instants. IDs are UUID strings. `owner_id` is an Entra object ID. `owner_id` is
an optional query parameter on all business endpoints; omitting it selects the
authenticated user. A different owner requires the API's `Admin` role.
Mutations require an `X-Request-ID` UUID. Reuse the same ID only for a retry
of the same actor, owner, operation and payload; a conflicting reuse is
rejected. `DELETE` additionally requires `X-Confirm-Destructive: true` after
the user confirms the action. If a response is lost, retry the same request ID
or inspect authoritative state; do not generate a new ID for a blind retry.

## User context

`GET /me` returns `{is_admin, users: [{id, name}]}` for the authenticated caller.
Standard users receive `is_admin: false` and an empty `users` array. Admins
receive the configured names of other allowlisted users. This endpoint never
changes identity based on an `owner_id` parameter.

Web and mobile default to the caller's own workspace. Only Admins see a
named-user filter; IDs remain internal selection values, not editable fields
or displayed owner labels. The API still authorizes every selected owner.
The directory is private deployment configuration, not a public client bundle
or a new directory permission. Invalid Admin directory configuration returns
503 rather than falling back to raw IDs.

## Projects

- `GET /projects?owner_id=...&include_archived=true` returns a JSON array.
- `POST /projects?owner_id=...` takes `{name}` and returns a project.
- `GET /projects/{id}?owner_id=...` returns a project.
- `PATCH /projects/{id}?owner_id=...` accepts `{name?, archived?}` and returns it.
- `DELETE /projects/{id}?owner_id=...` returns 204 and atomically unfiles all
  owned tasks, including completed tasks.

Project: `{id, owner_id, name, archived, created_at, updated_at}`.

## Tasks

- `GET /tasks?owner_id=...&view=all|inbox|today|upcoming|history&timezone=IANA`
  returns a JSON array. Optional `q`, `project_id` (`inbox` for null),
  `priority`, `label`, `due_from`, `due_to`, `completed` filters apply.
  Active views exclude completed tasks and tasks in archived projects. `history`
  includes completed tasks and all archived-project tasks, even incomplete ones.
- `POST /tasks?owner_id=...` accepts task creation fields and returns a task.
- `GET /tasks/{id}?owner_id=...` returns a task.
- `PATCH /tasks/{id}?owner_id=...` accepts mutable fields and returns the task.
- `DELETE /tasks/{id}?owner_id=...` returns 204.
- `GET /reminders/due?owner_id=...` returns eligible uncompleted tasks with a
  reminder instant at or before now, excluding archived projects.

Task: `{id, owner_id, project_id, title, description, due_date, due_at, priority,
labels, reminder_at, completed, completed_at, created_at, updated_at}`.
Mutable fields are `project_id`, `title`, `description`, `due_date`, `due_at`,
`priority`, `labels`, `reminder_at`, `completed`. `due_date` and `due_at` are
mutually exclusive. Priorities are `low`, `normal`, `high`. Nullable values
may be explicitly cleared. `completed_at` is maintained by the server.

Foreground clients poll due reminders every 15 seconds, with a healthy active
client tolerance of 20 seconds, deduplicating by `(task id, reminder_at)` for
the current active session and refetching on resume and mutations.
