import type {
  Project,
  Task,
  TaskInput,
  TaskPatch,
  TaskView,
  UserContext,
} from "../../../contracts/types";
import { validUuid } from "./logic";

export type Filters = {
  q?: string;
  project_id?: string;
  priority?: string;
  label?: string;
  due_from?: string;
  due_to?: string;
  completed?: string;
};

export function validateApiBaseUrl(base: string, allowLocalHttp = false): void {
  const parsed =
    /^(https?):\/\/([a-zA-Z0-9](?:[a-zA-Z0-9.-]*[a-zA-Z0-9])?|\[[a-fA-F0-9:.]+\])(?::([0-9]{1,5}))?(?:\/[^?#\\\s]*)?$/.exec(
      base,
    );
  if (
    !parsed ||
    (parsed[3] && (Number(parsed[3]) < 1 || Number(parsed[3]) > 65535))
  ) {
    throw new Error(
      "API URL must be a valid HTTPS URL without credentials, query or fragment.",
    );
  }
  if (
    parsed[1] !== "https" &&
    !(
      allowLocalHttp &&
      ["localhost", "127.0.0.1", "10.0.2.2"].includes(parsed[2].toLowerCase())
    )
  ) {
    throw new Error(
      "API URL must use HTTPS. Local HTTP requires an explicit development-only opt-in.",
    );
  }
}

export class UncertainMutation extends Error {
  constructor(public readonly retry: () => Promise<unknown>) {
    super(
      "The result is uncertain. Refresh and check server state; retry the same request ID, or dismiss only after reconciliation.",
    );
  }
}

export class Api {
  constructor(
    private base: string,
    private token: () => Promise<string>,
    private owner: string,
    private newRequestId: () => string,
    private allowLocalHttp = false,
  ) {}

  async request<T>(
    path: string,
    method = "GET",
    body?: unknown,
    params: Record<string, string | undefined> = {},
    confirmed = false,
  ): Promise<T> {
    validateApiBaseUrl(this.base, this.allowLocalHttp);
    const query: string[] = [];
    if (this.owner.trim())
      query.push(`owner_id=${encodeURIComponent(this.owner.trim())}`);
    for (const [key, value] of Object.entries(params))
      if (value)
        query.push(`${encodeURIComponent(key)}=${encodeURIComponent(value)}`);
    const url =
      this.base.replace(/\/+$/, "") +
      path +
      (query.length ? `?${query.join("&")}` : "");
    const mutation = method !== "GET";
    if (method === "DELETE" && !confirmed)
      throw new Error("Deletion requires explicit confirmation.");
    const requestId = mutation ? this.newRequestId() : "";
    const send = async (): Promise<T> => {
      const accessToken = await this.token();
      let response: Response;
      try {
        response = await fetch(url, {
          method,
          headers: {
            Authorization: `Bearer ${accessToken}`,
            ...(body !== undefined
              ? { "Content-Type": "application/json" }
              : {}),
            ...(mutation ? { "X-Request-ID": requestId } : {}),
            ...(method === "DELETE" ? { "X-Confirm-Destructive": "true" } : {}),
          },
          ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
        });
      } catch (error) {
        if (mutation) throw new UncertainMutation(send);
        throw error;
      }
      if (mutation && response.status >= 500) throw new UncertainMutation(send);
      if (!response.ok) {
        const message = await response.text();
        throw new Error(
          `API ${response.status}: ${message || response.statusText}`,
        );
      }
      if (response.status === 204) return undefined as T;
      try {
        return (await response.json()) as T;
      } catch (error) {
        if (mutation) throw new UncertainMutation(send);
        throw error;
      }
    };
    return send();
  }
  me = async (): Promise<UserContext> => {
    const invalid = "API returned an invalid account context.";
    const context = await new Api(
      this.base,
      this.token,
      "",
      this.newRequestId,
      this.allowLocalHttp,
    ).request<unknown>("/me");
    if (
      !context ||
      typeof context !== "object" ||
      !("is_admin" in context) ||
      typeof context.is_admin !== "boolean" ||
      !("users" in context) ||
      !Array.isArray(context.users) ||
      (!context.is_admin && context.users.length > 0)
    ) {
      throw new Error(invalid);
    }
    const ids = new Set<string>();
    const users = context.users.map((user: unknown) => {
      if (
        !user ||
        typeof user !== "object" ||
        !("id" in user) ||
        typeof user.id !== "string" ||
        !validUuid(user.id) ||
        ids.has(user.id.toLowerCase()) ||
        !("name" in user) ||
        typeof user.name !== "string" ||
        !user.name.trim() ||
        validUuid(user.name.trim()) ||
        Array.from(user.name).some((character) => {
          const code = character.charCodeAt(0);
          return code < 32 || code === 127;
        })
      ) {
        throw new Error(invalid);
      }
      ids.add(user.id.toLowerCase());
      return { id: user.id, name: user.name.trim() };
    });
    return { is_admin: context.is_admin, users };
  };
  projects = () =>
    this.request<Project[]>("/projects", "GET", undefined, {
      include_archived: "true",
    });
  tasks = (view: TaskView, zone: string, filters: Filters) =>
    this.request<Task[]>("/tasks", "GET", undefined, {
      view,
      timezone: zone,
      ...filters,
    });
  reminders = () => this.request<Task[]>("/reminders/due");
  createProject = (name: string) =>
    this.request<Project>("/projects", "POST", { name });
  updateProject = (id: string, patch: { name?: string; archived?: boolean }) =>
    this.request<Project>(
      `/projects/${encodeURIComponent(id)}`,
      "PATCH",
      patch,
    );
  deleteProject = (id: string, confirmed: boolean) =>
    this.request<void>(
      `/projects/${encodeURIComponent(id)}`,
      "DELETE",
      undefined,
      {},
      confirmed,
    );
  createTask = (task: TaskInput) => this.request<Task>("/tasks", "POST", task);
  updateTask = (id: string, task: TaskPatch) =>
    this.request<Task>(`/tasks/${encodeURIComponent(id)}`, "PATCH", task);
  deleteTask = (id: string, confirmed: boolean) =>
    this.request<void>(
      `/tasks/${encodeURIComponent(id)}`,
      "DELETE",
      undefined,
      {},
      confirmed,
    );
}
