import { useEffect, useMemo, useRef, useState } from "react";
import { ApiClient, type Filters, type PendingOperation } from "./api";
import { formatInstant } from "./dates";
import { TaskForm } from "./task-form";
import type { Project, Task, TaskInput, TaskView, UserContext } from "./types";

const views: { id: TaskView; label: string; icon: string }[] = [
  { id: "all", label: "All tasks", icon: "◫" },
  { id: "inbox", label: "Inbox", icon: "▣" },
  { id: "today", label: "Today", icon: "◷" },
  { id: "upcoming", label: "Upcoming", icon: "▦" },
  { id: "history", label: "History", icon: "◴" },
];
const initialFilters = (): Filters => ({
  view: "all",
  timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC",
  q: "",
  project_id: "",
  priority: "",
  label: "",
  due_from: "",
  due_to: "",
  completed: "",
});

export function Workspace({
  username,
  getToken,
  apiBase,
  accountId = "test",
  onSignOut,
}: {
  username: string;
  getToken: () => Promise<string>;
  apiBase: string;
  accountId?: string;
  onSignOut: () => void;
}) {
  const [owner, setOwner] = useState("");
  const [userContext, setUserContext] = useState<UserContext | null>(null);
  const [userError, setUserError] = useState("");
  const [userRefresh, setUserRefresh] = useState(0);
  const [filters, setFilters] = useState(initialFilters);
  const [timezoneInput, setTimezoneInput] = useState(filters.timezone);
  const [projects, setProjects] = useState<Project[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [refresh, setRefresh] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [reminderError, setReminderError] = useState("");
  const [reminders, setReminders] = useState<Task[]>([]);
  const [editor, setEditor] = useState<Task | "new" | null>(null);
  const [projectName, setProjectName] = useState("");
  const [pending, setPending] = useState(false);
  const [unresolved, setUnresolved] = useState<PendingOperation | null>(null);
  const seen = useRef(new Set<string>());
  const mutationInFlight = useRef(false);
  const client = useMemo(
    () =>
      new ApiClient(
        apiBase,
        getToken,
        owner,
        `todo-web:pending:${apiBase}:${accountId}`,
      ),
    [apiBase, getToken, owner, accountId],
  );
  const bump = () => setRefresh((n) => n + 1);
  const changeFilter = (patch: Partial<Filters>) =>
    setFilters((current) => ({ ...current, ...patch }));

  useEffect(() => {
    let active = true;
    setUserContext(null);
    setUserError("");
    const caller = new ApiClient(
      apiBase,
      getToken,
      "",
      `todo-web:pending:${apiBase}:${accountId}`,
    );
    void caller
      .me()
      .then((context) => {
        if (active) setUserContext(context);
      })
      .catch((e: unknown) => {
        if (active)
          setUserError(
            e instanceof Error ? e.message : "Could not load user access.",
          );
      });
    return () => {
      active = false;
    };
  }, [apiBase, getToken, accountId, userRefresh]);

  useEffect(() => {
    setReminders([]);
    setReminderError("");
  }, [owner]);
  useEffect(() => {
    try {
      setUnresolved(client.pending());
    } catch {
      setError("Cannot access saved operation state; changes are unavailable.");
    }
  }, [client]);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    Promise.all([client.projects(), client.tasks(filters)])
      .then(([nextProjects, nextTasks]) => {
        if (active) {
          setProjects(nextProjects);
          setTasks(nextTasks);
        }
      })
      .catch((e: unknown) => {
        if (active) {
          setProjects([]);
          setTasks([]);
          setError(e instanceof Error ? e.message : "Could not load tasks.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [client, filters, refresh]);

  useEffect(() => {
    let active = true;
    let inFlight = false;
    async function poll() {
      if (!active || document.visibilityState !== "visible" || inFlight) return;
      inFlight = true;
      try {
        const due = await client.reminders();
        if (!active) return;
        const eligible = due.filter(
          (task) =>
            !task.completed &&
            task.reminder_at &&
            (!task.project_id ||
              projects.some(
                (project) =>
                  project.id === task.project_id && !project.archived,
              )),
        );
        const keys = new Set(
          eligible.map((task) =>
            JSON.stringify([owner, task.id, task.reminder_at]),
          ),
        );
        const fresh = eligible.filter((task) => {
          const key = JSON.stringify([owner, task.id, task.reminder_at]);
          if (seen.current.has(key)) return false;
          seen.current.add(key);
          return true;
        });
        // Reconcile visible alerts against the API's current eligibility (which excludes archived projects).
        setReminders((previous) => [
          ...previous.filter((task) =>
            keys.has(JSON.stringify([owner, task.id, task.reminder_at])),
          ),
          ...fresh,
        ]);
        setReminderError("");
      } catch (e) {
        if (active)
          setReminderError(
            e instanceof Error ? e.message : "Reminder check failed.",
          );
      } finally {
        inFlight = false;
      }
    }
    void poll();
    const timer = window.setInterval(() => void poll(), 15000);
    const resume = () => {
      if (document.visibilityState === "visible") void poll();
    };
    document.addEventListener("visibilitychange", resume);
    window.addEventListener("focus", resume);
    return () => {
      active = false;
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", resume);
      window.removeEventListener("focus", resume);
    };
  }, [client, owner, refresh, projects]);

  async function mutate(action: () => Promise<unknown>) {
    if (mutationInFlight.current)
      throw new Error("Another change is in progress.");
    mutationInFlight.current = true;
    setPending(true);
    setError("");
    try {
      await action();
      setReminders([]);
      bump();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not save changes.");
      throw e;
    } finally {
      try {
        setUnresolved(client.pending());
      } catch {
        setError(
          "Cannot access saved operation state; changes are unavailable.",
        );
      }
      mutationInFlight.current = false;
      setPending(false);
    }
  }
  function run(action: () => Promise<unknown>) {
    void mutate(action).catch(() => {});
  }
  function selectOwner(value: string) {
    if (mutationInFlight.current || unresolved) {
      setError("Resolve the current change before switching users.");
      return;
    }
    if (
      !userContext?.is_admin ||
      (value && !userContext.users.some((user) => user.id === value))
    ) {
      setError("Select an available user.");
      return;
    }
    setOwner(value);
    setError("");
    setEditor(null);
    setTasks([]);
    setProjects([]);
    changeFilter({ project_id: "" });
  }
  async function saveTask(input: TaskInput) {
    await mutate(() =>
      editor && editor !== "new"
        ? client.updateTask(editor.id, input)
        : client.createTask(input),
    );
    setEditor(null);
  }
  const title = views.find((v) => v.id === filters.view)?.label ?? "Tasks";
  const projectMap = new Map(projects.map((p) => [p.id, p]));

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">✳</span>
          <div>
            <strong>TaskHarbor</strong>
            <small>Your tasks. One place.</small>
          </div>
        </div>
        <div className="sidebar-label">WORKSPACE</div>
        <nav aria-label="Task views">
          {views.map((view) => (
            <button
              key={view.id}
              className={`nav-item ${filters.view === view.id ? "active" : ""}`}
              aria-current={filters.view === view.id ? "page" : undefined}
              onClick={() => changeFilter({ view: view.id })}
            >
              <span aria-hidden="true">{view.icon}</span>
              {view.label}
            </button>
          ))}
        </nav>
        <div className="sidebar-label">
          YOUR PROJECTS{" "}
          <span>{projects.filter((p) => !p.archived).length}</span>
        </div>
        <div className="project-nav">
          <button
            className={`project-link ${filters.project_id === "inbox" ? "selected" : ""}`}
            onClick={() =>
              changeFilter({
                project_id: filters.project_id === "inbox" ? "" : "inbox",
              })
            }
          >
            <i />
            Inbox
          </button>
          {projects
            .filter((p) => !p.archived)
            .map((p) => (
              <button
                key={p.id}
                className={`project-link ${filters.project_id === p.id ? "selected" : ""}`}
                onClick={() =>
                  changeFilter({
                    project_id: filters.project_id === p.id ? "" : p.id,
                  })
                }
              >
                <i />
                {p.name}
              </button>
            ))}
        </div>
        <div className="sidebar-bottom">
          <div className="avatar">{username.slice(0, 1).toUpperCase()}</div>
          <div className="account">
            <strong>{username}</strong>
            <button className="text-button" onClick={onSignOut}>
              Sign out
            </button>
          </div>
        </div>
      </aside>
      <main className="main">
        <header className="topbar">
          <span>
            YOUR WORKSPACE <span aria-hidden="true">/</span>{" "}
            {title.toUpperCase()}
          </span>
          <button className="primary" onClick={() => setEditor("new")}>
            ＋ <span>New task</span>
          </button>
        </header>
        <div className="content">
          <div className="page-heading">
            <div>
              <p className="eyebrow">A LITTLE PROGRESS EVERY DAY</p>
              <h1>
                {title}
                <span className="heading-dot">.</span>
              </h1>
              <p>
                {filters.view === "history"
                  ? "Completed tasks and everything in archived projects, including incomplete tasks."
                  : "A little clarity for everything on your plate."}
              </p>
            </div>
            <div className="task-count">
              <strong>{tasks.length}</strong>
              <span> {tasks.length === 1 ? "TASK" : "TASKS"}</span>
            </div>
          </div>
          {userContext?.is_admin && (
            <div
              className="owner-form"
              role="group"
              aria-label="Admin user filter"
            >
              <label htmlFor="owner">View user</label>
              <select
                id="owner"
                value={owner}
                disabled={pending || unresolved !== null || loading}
                onChange={(e) => selectOwner(e.target.value)}
              >
                <option value="">My tasks</option>
                {userContext.users.map((user) => (
                  <option key={user.id} value={user.id}>
                    {user.name}
                  </option>
                ))}
              </select>
              <span className="hint">
                Admin view. Changes apply to the selected user.
              </span>
            </div>
          )}
          {userError && (
            <div role="alert" className="notice error">
              User filter unavailable: {userError}{" "}
              <button
                className="text-button"
                onClick={() => setUserRefresh((n) => n + 1)}
              >
                Retry user access
              </button>
            </div>
          )}
          {error && (
            <div role="alert" className="notice error">
              {error}{" "}
              <button className="text-button" onClick={() => setError("")}>
                Dismiss
              </button>
            </div>
          )}
          {unresolved && (
            <div className="notice recovery" role="status">
              <div>
                <strong>Change outcome unknown</strong>
                <p>
                  A previous {unresolved.method} for {unresolved.path} may have
                  succeeded. Retry with the same request ID, then refresh its
                  owner’s data. Do not start a new operation until resolved.
                </p>
                <span className="hint">
                  Request {unresolved.id} ·{" "}
                  {unresolved.owner
                    ? (userContext?.users.find(
                        (user) => user.id === unresolved.owner,
                      )?.name ?? "Saved workspace")
                    : "My tasks"}
                </span>
              </div>
              <button
                className="secondary"
                disabled={pending}
                onClick={() => {
                  if (
                    unresolved.method === "DELETE" &&
                    !window.confirm(
                      "Retry the previously confirmed deletion with the same request ID?",
                    )
                  )
                    return;
                  void mutate(() => client.retryPending())
                    .then(() => {
                      setOwner(unresolved.owner);
                      changeFilter({ project_id: "" });
                    })
                    .catch(() => {});
                }}
              >
                Retry and reconcile
              </button>
            </div>
          )}
          {reminderError && (
            <div role="status" className="notice error">
              Reminder checks unavailable: {reminderError}
            </div>
          )}
          <div aria-live="polite">
            {reminders.map((task) => (
              <div
                className="notice reminder"
                key={`${task.id}:${task.reminder_at}`}
              >
                <span>
                  ◷ <strong>Reminder:</strong> {task.title}
                </span>
                <button
                  className="text-button"
                  onClick={() =>
                    setReminders((items) =>
                      items.filter((item) => item !== task),
                    )
                  }
                >
                  Dismiss
                </button>
              </div>
            ))}
          </div>
          {editor && (
            <TaskForm
              key={editor === "new" ? "new" : editor.id}
              task={editor === "new" ? undefined : editor}
              projects={projects}
              onSave={saveTask}
              onCancel={() => setEditor(null)}
            />
          )}
          <section className="task-panel" aria-label="Tasks">
            <div className="toolbar">
              <label className="search">
                <span aria-hidden="true">⌕</span>
                <span className="sr-only">Search tasks</span>
                <input
                  type="search"
                  placeholder="Search your tasks..."
                  value={filters.q}
                  onChange={(e) => changeFilter({ q: e.target.value })}
                />
              </label>
              <details className="filter-details">
                <summary>☷ &nbsp; Filters</summary>
                <div className="filter-grid">
                  <label>
                    Project
                    <select
                      value={filters.project_id}
                      onChange={(e) =>
                        changeFilter({ project_id: e.target.value })
                      }
                    >
                      <option value="">All projects</option>
                      <option value="inbox">Inbox</option>
                      {projects.map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.name}
                          {p.archived ? " (archived)" : ""}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Priority
                    <select
                      value={filters.priority}
                      onChange={(e) =>
                        changeFilter({ priority: e.target.value })
                      }
                    >
                      <option value="">Any priority</option>
                      <option value="low">Low</option>
                      <option value="normal">Normal</option>
                      <option value="high">High</option>
                    </select>
                  </label>
                  <label>
                    Label
                    <input
                      value={filters.label}
                      onChange={(e) => changeFilter({ label: e.target.value })}
                    />
                  </label>
                  <label>
                    Due from
                    <input
                      type="date"
                      value={filters.due_from}
                      onChange={(e) =>
                        changeFilter({ due_from: e.target.value })
                      }
                    />
                  </label>
                  <label>
                    Due to
                    <input
                      type="date"
                      value={filters.due_to}
                      onChange={(e) => changeFilter({ due_to: e.target.value })}
                    />
                  </label>
                  <label>
                    Completion
                    <select
                      value={filters.completed}
                      onChange={(e) =>
                        changeFilter({ completed: e.target.value })
                      }
                    >
                      <option value="">Any status</option>
                      <option value="true">Completed</option>
                      <option value="false">Incomplete</option>
                    </select>
                  </label>
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      try {
                        new Intl.DateTimeFormat("en", {
                          timeZone: timezoneInput,
                        });
                        changeFilter({ timezone: timezoneInput });
                        setError("");
                      } catch {
                        setError(
                          "Enter a valid IANA time zone, such as America/Chicago.",
                        );
                      }
                    }}
                  >
                    <label>
                      View time zone (IANA)
                      <input
                        value={timezoneInput}
                        onChange={(e) => setTimezoneInput(e.target.value)}
                      />
                    </label>
                    <button className="secondary" type="submit">
                      Apply time zone
                    </button>
                  </form>
                  <button
                    className="text-button"
                    onClick={() => {
                      const next = initialFilters();
                      setFilters({ ...next, view: filters.view });
                      setTimezoneInput(next.timezone);
                    }}
                  >
                    Clear filters
                  </button>
                </div>
              </details>
            </div>
            <div className="list-heading">
              <span>TASK</span>
              <span>DETAILS</span>
            </div>
            {loading ? (
              <p className="empty" role="status">
                Loading tasks…
              </p>
            ) : tasks.length === 0 ? (
              <div className="empty">
                <div className="empty-icon">✳</div>
                <h2>Nothing on your list</h2>
                <p>Enjoy the breathing room, or add something new.</p>
              </div>
            ) : (
              <ul className="task-list">
                {tasks.map((task) => {
                  const project = task.project_id
                    ? projectMap.get(task.project_id)
                    : undefined;
                  return (
                    <li className="task-row" key={task.id}>
                      <input
                        className="check"
                        type="checkbox"
                        checked={task.completed}
                        disabled={pending}
                        aria-label={`${task.completed ? "Mark incomplete" : "Complete"} ${task.title}`}
                        onChange={(e) =>
                          run(() =>
                            client.updateTask(task.id, {
                              completed: e.target.checked,
                            }),
                          )
                        }
                      />
                      <div className="task-body">
                        <strong className={task.completed ? "done" : ""}>
                          {task.title}
                        </strong>
                        {task.description && <p>{task.description}</p>}
                        <div className="task-meta">
                          <span>
                            {project?.name ??
                              (task.project_id ? "Project" : "Inbox")}
                            {project?.archived ? " · archived" : ""}
                          </span>
                          {task.labels.map((label, index) => (
                            <span key={`${label}-${index}`} className="tag">
                              #{label}
                            </span>
                          ))}
                          {task.completed && (
                            <span>
                              Completed
                              {task.completed_at
                                ? ` ${formatInstant(task.completed_at, filters.timezone)}`
                                : ""}
                            </span>
                          )}
                        </div>
                      </div>
                      <div className="task-side">
                        <span className={`priority ${task.priority}`}>
                          {task.priority}
                        </span>
                        {task.due_date && <span>◷ {task.due_date}</span>}
                        {task.due_at && (
                          <span>
                            ◷ {formatInstant(task.due_at, filters.timezone)}
                          </span>
                        )}
                        {task.reminder_at && (
                          <span>
                            Reminder{" "}
                            {formatInstant(task.reminder_at, filters.timezone)}
                          </span>
                        )}
                        <div className="row-actions">
                          <button onClick={() => setEditor(task)}>Edit</button>
                          <button
                            disabled={pending}
                            onClick={() => {
                              if (
                                window.confirm(
                                  `Delete “${task.title}”? This cannot be undone.`,
                                )
                              )
                                run(() => client.deleteTask(task.id));
                            }}
                          >
                            Delete
                          </button>
                        </div>
                      </div>
                    </li>
                  );
                })}
              </ul>
            )}
          </section>
          <section className="projects-panel">
            <div className="section-heading">
              <div>
                <p className="eyebrow">KEEP THINGS ORGANIZED</p>
                <h2>Projects</h2>
              </div>
            </div>
            <form
              className="add-project"
              onSubmit={(e) => {
                e.preventDefault();
                const name = projectName.trim();
                if (name)
                  void mutate(() => client.createProject(name))
                    .then(() => setProjectName(""))
                    .catch(() => {});
              }}
            >
              <label className="sr-only" htmlFor="project-name">
                New project name
              </label>
              <input
                id="project-name"
                value={projectName}
                onChange={(e) => setProjectName(e.target.value)}
                placeholder="New project name"
                required
              />
              <button className="secondary" disabled={pending}>
                ＋ Add project
              </button>
            </form>
            {projects.length === 0 ? (
              <p className="hint">
                No projects yet. Create one to bring related tasks together.
              </p>
            ) : (
              <ul className="project-list">
                {projects.map((project) => (
                  <li key={project.id}>
                    <div>
                      <strong>{project.name}</strong>
                      {project.archived && (
                        <span className="tag">Archived</span>
                      )}
                    </div>
                    <div className="row-actions">
                      <button
                        disabled={pending}
                        onClick={() => {
                          const name = window
                            .prompt("Rename project", project.name)
                            ?.trim();
                          if (name && name !== project.name)
                            run(() =>
                              client.updateProject(project.id, { name }),
                            );
                        }}
                      >
                        Rename
                      </button>
                      <button
                        disabled={pending}
                        onClick={() => {
                          if (
                            !project.archived &&
                            !window.confirm(
                              `Archive “${project.name}”? Its tasks will move to history.`,
                            )
                          )
                            return;
                          run(() =>
                            client.updateProject(project.id, {
                              archived: !project.archived,
                            }),
                          );
                        }}
                      >
                        {project.archived ? "Restore" : "Archive"}
                      </button>
                      <button
                        disabled={pending}
                        onClick={() => {
                          if (
                            window.confirm(
                              `Delete “${project.name}”? All its tasks, including completed tasks, will be moved to Inbox.`,
                            )
                          )
                            run(() => client.deleteProject(project.id));
                        }}
                      >
                        Delete
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>
          <footer>
            Made for a little more focus. <span>✳</span>
          </footer>
        </div>
      </main>
    </div>
  );
}
