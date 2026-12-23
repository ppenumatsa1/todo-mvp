import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Workspace } from "./workspace";

const alice = "11111111-1111-1111-1111-111111111111";
const standardContext = { is_admin: false, users: [] };
const task = {
  id: "task-1",
  owner_id: "owner",
  project_id: null,
  title: "Pay attention",
  description: null,
  due_date: null,
  due_at: null,
  priority: "normal",
  labels: [],
  reminder_at: "2026-01-01T10:00:00Z",
  completed: false,
  completed_at: null,
  created_at: "2026-01-01T00:00:00Z",
  updated_at: "2026-01-01T00:00:00Z",
};
afterEach(() => {
  cleanup();
  localStorage.clear();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});
describe("workspace", () => {
  it("polls reminders, deduplicates on focus, and rechecks after mutation", async () => {
    const calls: string[] = [];
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: URL, init: RequestInit) => {
        calls.push(`${init.method} ${url.pathname}`);
        if (url.pathname === "/me")
          return new Response(JSON.stringify(standardContext));
        if (init.method === "PATCH") return new Response(JSON.stringify(task));
        if (url.pathname === "/tasks" || url.pathname === "/reminders/due")
          return new Response(JSON.stringify([task]));
        return new Response("[]");
      }),
    );
    const timer = vi.spyOn(window, "setInterval");
    render(
      <Workspace
        apiBase="https://example.test"
        getToken={async () => "token"}
        username="Test"
        onSignOut={() => {}}
      />,
    );
    expect(await screen.findByText("Reminder:")).toBeInTheDocument();
    expect(timer).toHaveBeenCalledWith(expect.any(Function), 15000);
    await act(async () => {
      window.dispatchEvent(new Event("focus"));
    });
    await waitFor(() =>
      expect(
        calls.filter((s) => s === "GET /reminders/due").length,
      ).toBeGreaterThanOrEqual(2),
    );
    expect(screen.getAllByText("Reminder:")).toHaveLength(1);
    fireEvent.click(
      await screen.findByRole("checkbox", { name: "Complete Pay attention" }),
    );
    await waitFor(() =>
      expect(
        calls.filter((s) => s === "GET /reminders/due").length,
      ).toBeGreaterThanOrEqual(3),
    );
    await waitFor(() =>
      expect(screen.queryByText("Reminder:")).not.toBeInTheDocument(),
    );
  });
  it("defaults standard users to their own tasks without any owner controls", async () => {
    const urls: URL[] = [];
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: URL) => {
        urls.push(url);
        return new Response(
          JSON.stringify(url.pathname === "/me" ? standardContext : []),
        );
      }),
    );
    render(
      <Workspace
        apiBase="https://example.test"
        getToken={async () => "token"}
        username="Test"
        onSignOut={() => {}}
      />,
    );
    await waitFor(() =>
      expect(urls.some((url) => url.pathname === "/me")).toBe(true),
    );
    expect(
      screen.queryByRole("group", { name: "Admin user filter" }),
    ).not.toBeInTheDocument();
    expect(screen.queryByLabelText("Viewing owner")).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Apply owner" }),
    ).not.toBeInTheDocument();
    expect(urls.every((url) => !url.searchParams.has("owner_id"))).toBe(true);
  });
  it("lets Admin choose names and return to self while preserving history entries", async () => {
    const urls: URL[] = [];
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: URL) => {
        urls.push(url);
        if (url.pathname === "/me")
          return new Response(
            JSON.stringify({
              is_admin: true,
              users: [{ id: alice, name: "Alice" }],
            }),
          );
        return new Response(
          JSON.stringify(url.pathname === "/tasks" ? [task] : []),
        );
      }),
    );
    render(
      <Workspace
        apiBase="https://example.test"
        getToken={async () => "token"}
        username="Test"
        onSignOut={() => {}}
      />,
    );
    const userFilter = await screen.findByRole("combobox", {
      name: "View user",
    });
    await waitFor(() => expect(userFilter).toBeEnabled());
    expect(userFilter).toHaveValue("");
    expect(
      urls
        .filter((url) => url.pathname === "/tasks")
        .every((url) => !url.searchParams.has("owner_id")),
    ).toBe(true);
    expect(screen.getByRole("option", { name: "Alice" })).toBeInTheDocument();
    expect(screen.queryByText(alice)).not.toBeInTheDocument();
    fireEvent.change(userFilter, {
      target: { value: alice },
    });
    fireEvent.click(screen.getByRole("button", { name: /History/ }));
    await waitFor(() =>
      expect(
        urls.some(
          (url) =>
            url.pathname === "/tasks" &&
            url.searchParams.get("view") === "history" &&
            url.searchParams.get("owner_id") === alice,
        ),
      ).toBe(true),
    );
    expect(
      await screen.findByRole("checkbox", { name: "Complete Pay attention" }),
    ).not.toBeChecked();
    await waitFor(() => expect(userFilter).toBeEnabled());
    const beforeReset = urls.length;
    fireEvent.change(userFilter, { target: { value: "" } });
    await waitFor(() =>
      expect(
        urls
          .slice(beforeReset)
          .some(
            (url) =>
              url.pathname === "/tasks" && !url.searchParams.has("owner_id"),
          ),
      ).toBe(true),
    );
  });
  it("keeps owner controls hidden on profile failure and retries explicitly", async () => {
    let profileRequests = 0;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: URL) => {
        if (url.pathname === "/me") {
          profileRequests++;
          return profileRequests === 1
            ? new Response(
                JSON.stringify({ detail: "User access unavailable" }),
                { status: 503 },
              )
            : new Response(JSON.stringify(standardContext));
        }
        return new Response("[]");
      }),
    );
    render(
      <Workspace
        apiBase="https://example.test"
        getToken={async () => "token"}
        username="Test"
        onSignOut={() => {}}
      />,
    );
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "User access unavailable",
    );
    expect(
      screen.queryByRole("group", { name: "Admin user filter" }),
    ).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Retry user access" }));
    await waitFor(() => expect(profileRequests).toBe(2));
    await waitFor(() =>
      expect(screen.queryByRole("alert")).not.toBeInTheDocument(),
    );
    expect(
      screen.queryByRole("group", { name: "Admin user filter" }),
    ).not.toBeInTheDocument();
  });
  it("shows incomplete archived tasks in history but never shows their reminders", async () => {
    const archivedTask = { ...task, project_id: "archived-project" };
    const project = {
      id: "archived-project",
      owner_id: "owner",
      name: "Old project",
      archived: true,
      created_at: task.created_at,
      updated_at: task.updated_at,
    };
    vi.stubGlobal(
      "fetch",
      vi.fn(
        async (url: URL) =>
          new Response(
            JSON.stringify(
              url.pathname === "/me"
                ? standardContext
                : url.pathname === "/projects"
                  ? [project]
                  : [archivedTask],
            ),
          ),
      ),
    );
    render(
      <Workspace
        apiBase="https://example.test"
        getToken={async () => "token"}
        username="Test"
        onSignOut={() => {}}
      />,
    );
    fireEvent.click(screen.getByRole("button", { name: /History/ }));
    expect(
      await screen.findByRole("checkbox", { name: "Complete Pay attention" }),
    ).not.toBeChecked();
    expect(screen.queryByText("Reminder:")).not.toBeInTheDocument();
  });
  it("does not delete without a local confirmation", async () => {
    const fetchMock = vi.fn(
      async (url: URL, _init?: RequestInit) =>
        new Response(
          JSON.stringify(
            url.pathname === "/me"
              ? standardContext
              : url.pathname === "/tasks"
                ? [task]
                : [],
          ),
        ),
    );
    vi.stubGlobal("fetch", fetchMock);
    vi.spyOn(window, "confirm").mockReturnValue(false);
    render(
      <Workspace
        apiBase="https://example.test"
        getToken={async () => "token"}
        username="Test"
        onSignOut={() => {}}
      />,
    );
    fireEvent.click(await screen.findByRole("button", { name: "Delete" }));
    expect(window.confirm).toHaveBeenCalled();
    expect(
      fetchMock.mock.calls.some(
        ([, init]) => (init as RequestInit | undefined)?.method === "DELETE",
      ),
    ).toBe(false);
  });
});
