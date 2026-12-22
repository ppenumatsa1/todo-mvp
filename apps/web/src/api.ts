import type {
  Project,
  Task,
  TaskInput,
  TaskPatch,
  TaskView,
  UserContext,
  UserOption,
} from "./types";

export interface Filters {
  view: TaskView;
  timezone: string;
  q: string;
  project_id: string;
  priority: string;
  label: string;
  due_from: string;
  due_to: string;
  completed: string;
}

export interface PendingOperation {
  id: string;
  owner: string;
  path: string;
  method: "POST" | "PATCH" | "DELETE";
  body?: unknown;
}
class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
  ) {
    super(message);
  }
}

export class ApiClient {
  constructor(
    private base: string,
    private token: () => Promise<string>,
    private owner: string,
    private storageKey = "todo-web:pending",
  ) {}

  pending(): PendingOperation | null {
    const raw = localStorage.getItem(this.storageKey);
    if (!raw) return null;
    return JSON.parse(raw) as PendingOperation;
  }

  private async request<T>(
    path: string,
    params: Record<string, string> = {},
    method = "GET",
    body?: unknown,
    requestId?: string,
  ): Promise<T> {
    const url = new URL(`${this.base}${path}`);
    if (this.owner) url.searchParams.set("owner_id", this.owner);
    for (const [key, value] of Object.entries(params))
      if (value !== "") url.searchParams.set(key, value);
    const token = await this.token();
    const response = await fetch(url, {
      method,
      headers: {
        Authorization: `Bearer ${token}`,
        ...(body !== undefined ? { "Content-Type": "application/json" } : {}),
        ...(requestId ? { "X-Request-ID": requestId } : {}),
        ...(method === "DELETE" ? { "X-Confirm-Destructive": "true" } : {}),
      },
      ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
    });
    if (!response.ok) {
      let detail = "";
      try {
        const data: unknown = await response.json();
        if (
          typeof data === "object" &&
          data !== null &&
          "detail" in data &&
          typeof data.detail === "string"
        )
          detail = data.detail;
      } catch {
        /* Response may not be JSON. */
      }
      throw new ApiError(
        detail || `Request failed (${response.status} ${response.statusText}).`,
        response.status,
      );
    }
    if (response.status === 204) return undefined as T;
    return response.json() as Promise<T>;
  }

  private async mutate<T>(
    path: string,
    method: PendingOperation["method"],
    body?: unknown,
  ): Promise<T> {
    if (this.pending())
      throw new Error(
        "Resolve the previous uncertain operation before making another change.",
      );
    const operation: PendingOperation = {
      id: crypto.randomUUID(),
      owner: this.owner,
      path,
      method,
      ...(body !== undefined ? { body } : {}),
    };
    // Persist before sending; without storage, fail closed rather than lose the retry ID.
    localStorage.setItem(this.storageKey, JSON.stringify(operation));
    try {
      const result = await this.request<T>(
        path,
        {},
        method,
        body,
        operation.id,
      );
      localStorage.removeItem(this.storageKey);
      return result;
    } catch (error) {
      // On the initial attempt, these responses mean the request was rejected.
      // A 409 or transport/server error remains uncertain and needs the same ID.
      if (
        error instanceof ApiError &&
        error.status >= 400 &&
        error.status < 500 &&
        error.status !== 409
      )
        localStorage.removeItem(this.storageKey);
      throw error;
    }
  }

  async retryPending(): Promise<void> {
    const operation = this.pending();
    if (!operation) return;
    const original = new ApiClient(
      this.base,
      this.token,
      operation.owner,
      this.storageKey,
    );
    await original.request(
      operation.path,
      {},
      operation.method,
      operation.body,
      operation.id,
    );
    localStorage.removeItem(this.storageKey);
  }

  async me(): Promise<UserContext> {
    const caller = new ApiClient(this.base, this.token, "", this.storageKey);
    const data = await caller.request<unknown>("/me");
    const invalid = () => new Error("Invalid user access response.");
    if (
      typeof data !== "object" ||
      data === null ||
      !("is_admin" in data) ||
      typeof data.is_admin !== "boolean" ||
      !("users" in data) ||
      !Array.isArray(data.users)
    )
      throw invalid();
    const users: UserOption[] = [];
    const entries: unknown[] = data.users;
    for (const entry of entries) {
      if (
        typeof entry !== "object" ||
        entry === null ||
        !("id" in entry) ||
        typeof entry.id !== "string" ||
        !/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(
          entry.id,
        ) ||
        !("name" in entry) ||
        typeof entry.name !== "string" ||
        !entry.name.trim()
      )
        throw invalid();
      users.push({ id: entry.id, name: entry.name });
    }
    if (!data.is_admin && users.length) throw invalid();
    return { is_admin: data.is_admin, users };
  }

  projects = () =>
    this.request<Project[]>("/projects", { include_archived: "true" });
  createProject = (name: string) =>
    this.mutate<Project>("/projects", "POST", { name });
  updateProject = (id: string, patch: { name?: string; archived?: boolean }) =>
    this.mutate<Project>(`/projects/${encodeURIComponent(id)}`, "PATCH", patch);
  deleteProject = (id: string) =>
    this.mutate<void>(`/projects/${encodeURIComponent(id)}`, "DELETE");
  tasks = (filters: Filters) => this.request<Task[]>("/tasks", { ...filters });
  createTask = (task: TaskInput) => this.mutate<Task>("/tasks", "POST", task);
  updateTask = (id: string, task: TaskPatch) =>
    this.mutate<Task>(`/tasks/${encodeURIComponent(id)}`, "PATCH", task);
  deleteTask = (id: string) =>
    this.mutate<void>(`/tasks/${encodeURIComponent(id)}`, "DELETE");
  reminders = () => this.request<Task[]>("/reminders/due");
}
