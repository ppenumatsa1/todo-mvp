import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiClient, type Filters } from "./api";

const filters: Filters = {
  view: "history",
  timezone: "America/Chicago",
  q: "find me",
  project_id: "inbox",
  priority: "high",
  label: "work",
  due_from: "2026-01-01",
  due_to: "2026-12-31",
  completed: "false",
};
afterEach(() => {
  localStorage.clear();
  vi.unstubAllGlobals();
});
describe("API contract", () => {
  it("reads validated caller access without carrying a selected owner", async () => {
    const context = {
      is_admin: true,
      users: [{ id: "11111111-1111-1111-1111-111111111111", name: "Alice" }],
    };
    const fetchMock = vi
      .fn()
      .mockResolvedValue(new Response(JSON.stringify(context)));
    vi.stubGlobal("fetch", fetchMock);
    const api = new ApiClient(
      "https://example.test",
      async () => "token",
      "selected-owner",
    );
    await expect(api.me()).resolves.toEqual(context);
    expect(fetchMock.mock.calls[0][0].toString()).toBe(
      "https://example.test/me",
    );
  });
  it.each([
    null,
    { is_admin: "true", users: [] },
    { is_admin: true, users: [{ id: "not-an-id", name: "Alice" }] },
    {
      is_admin: true,
      users: [{ id: "11111111-1111-1111-1111-111111111111", name: "" }],
    },
    {
      is_admin: false,
      users: [{ id: "11111111-1111-1111-1111-111111111111", name: "Alice" }],
    },
  ])(
    "rejects malformed or privacy-inconsistent user access: %j",
    async (context) => {
      vi.stubGlobal(
        "fetch",
        vi.fn().mockResolvedValue(new Response(JSON.stringify(context))),
      );
      await expect(
        new ApiClient("https://example.test", async () => "token", "").me(),
      ).rejects.toThrow("Invalid user access response.");
    },
  );
  it("sends bearer token, explicit owner, and all filters without discarding false", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(new Response("[]", { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    const api = new ApiClient(
      "https://example.test/api",
      async () => "token",
      "owner-id",
    );
    await api.tasks(filters);
    const [url, options] = fetchMock.mock.calls[0];
    expect(url.toString()).toBe(
      "https://example.test/api/tasks?owner_id=owner-id&view=history&timezone=America%2FChicago&q=find+me&project_id=inbox&priority=high&label=work&due_from=2026-01-01&due_to=2026-12-31&completed=false",
    );
    expect(options.headers.Authorization).toBe("Bearer token");
  });
  it("omits default owner, includes archived projects, and accepts 204 deletes", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(new Response("[]"))
      .mockResolvedValueOnce(new Response(null, { status: 204 }));
    vi.stubGlobal("fetch", fetchMock);
    const api = new ApiClient("https://example.test", async () => "token", "");
    await api.projects();
    await api.deleteProject("abc");
    expect(fetchMock.mock.calls[0][0].toString()).toBe(
      "https://example.test/projects?include_archived=true",
    );
    expect(fetchMock.mock.calls[1][1].method).toBe("DELETE");
    expect(fetchMock.mock.calls[1][1].headers["X-Request-ID"]).toMatch(
      /^[a-f0-9-]{36}$/i,
    );
    expect(fetchMock.mock.calls[1][1].headers["X-Confirm-Destructive"]).toBe(
      "true",
    );
  });
  it("propagates API authorization errors", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: "Admin required" }), {
          status: 403,
        }),
      ),
    );
    await expect(
      new ApiClient(
        "https://example.test",
        async () => "token",
        "owner",
      ).reminders(),
    ).rejects.toThrow("Admin required");
  });
  it("persists an uncertain mutation and replays its exact ID, owner and body", async () => {
    const fetchMock = vi
      .fn()
      .mockRejectedValueOnce(new TypeError("network"))
      .mockResolvedValueOnce(new Response(JSON.stringify({ id: "created" })));
    vi.stubGlobal("fetch", fetchMock);
    const api = new ApiClient(
      "https://example.test",
      async () => "token",
      "owner",
    );
    await expect(api.createProject("Name")).rejects.toThrow("network");
    const saved = api.pending();
    expect(saved).toMatchObject({
      owner: "owner",
      path: "/projects",
      method: "POST",
      body: { name: "Name" },
    });
    await new ApiClient(
      "https://example.test",
      async () => "token",
      "different",
    ).retryPending();
    expect(fetchMock.mock.calls[1][0].searchParams.get("owner_id")).toBe(
      "owner",
    );
    expect(fetchMock.mock.calls[1][1].headers["X-Request-ID"]).toBe(saved?.id);
    expect(fetchMock.mock.calls[1][1].body).toBe(
      fetchMock.mock.calls[0][1].body,
    );
    expect(api.pending()).toBeNull();
  });
});
