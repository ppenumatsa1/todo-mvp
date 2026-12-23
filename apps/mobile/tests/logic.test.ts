import { test } from "node:test";
import assert from "node:assert/strict";
import type { Task } from "../../../contracts/types";
import {
  canSelectOwner,
  eligibleReminders,
  newReminders,
  preferredSignInBrowser,
  toInstant,
  validDateOnly,
  validTenantId,
} from "../src/logic";
import { Api, UncertainMutation, validateApiBaseUrl } from "../src/api";

test("date-only validation does not shift dates or admit impossible days", () => {
  assert.equal(validDateOnly("2024-02-29"), true);
  assert.equal(validDateOnly("2025-02-29"), false);
  assert.equal(validDateOnly("2025-13-01"), false);
  assert.equal(validDateOnly("2025-1-01"), false);
});

test("sign-in prefers Chrome or Edge when available, otherwise keeps the default", () => {
  assert.equal(
    preferredSignInBrowser(["com.brave.browser", "com.android.chrome"]),
    "com.android.chrome",
  );
  assert.equal(
    preferredSignInBrowser(["com.brave.browser", "com.microsoft.emmx"]),
    "com.microsoft.emmx",
  );
  assert.equal(preferredSignInBrowser(["com.brave.browser"]), undefined);
  assert.equal(preferredSignInBrowser([]), undefined);
});

test("single-tenant authority requires an explicit tenant UUID", () => {
  assert.equal(validTenantId("aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"), true);
  for (const value of ["", "common", "organizations", "consumers", "bad/id"]) {
    assert.equal(validTenantId(value), false);
  }
});

test("owner selection defaults to self and requires server Admin context and a named option", () => {
  const option = { id: "permitted-owner", name: "Example owner" };
  assert.equal(canSelectOwner(null, ""), true);
  assert.equal(canSelectOwner(null, option.id), false);
  assert.equal(
    canSelectOwner({ is_admin: false, users: [option] }, option.id),
    false,
  );
  assert.equal(
    canSelectOwner({ is_admin: true, users: [option] }, option.id),
    true,
  );
  assert.equal(
    canSelectOwner({ is_admin: true, users: [option] }, "unlisted-owner"),
    false,
  );
  assert.equal(canSelectOwner({ is_admin: true, users: [] }, ""), true);
});

test("bearer destinations require HTTPS except opted-in local development", async () => {
  assert.doesNotThrow(() => validateApiBaseUrl("https://api.example.test/v1"));
  for (const url of [
    "http://example.test",
    "http://10.0.2.2",
    "https://trusted.test@evil.test",
    "https://evil.test\\@trusted.test",
    "https://example.test/?other=1",
  ]) {
    assert.throws(() => validateApiBaseUrl(url));
  }
  for (const url of [
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "http://10.0.2.2:8000",
  ]) {
    assert.doesNotThrow(() => validateApiBaseUrl(url, true));
  }
  assert.throws(() => validateApiBaseUrl("http://10.0.2.2.evil.test", true));
  let tokenRequested = false;
  const api = new Api(
    "http://example.test",
    async () => {
      tokenRequested = true;
      return "token";
    },
    "",
    () => "id",
  );
  await assert.rejects(() => api.projects(), /HTTPS/);
  assert.equal(tokenRequested, false);
});

test("instants preserve explicit offsets and reject invalid date-times", () => {
  assert.equal(
    toInstant("2026-03-08T01:30:45.123456-05:00"),
    "2026-03-08T01:30:45.123456-05:00",
  );
  assert.equal(toInstant("2026-03-08T12:30Z"), "2026-03-08T12:30Z");
  assert.throws(() => toInstant("2026-02-30T12:00Z"));
  assert.throws(() => toInstant("2026-01-01T25:00Z"));
});

test("local DST gaps and overlaps are rejected, but explicit offsets work", () => {
  const previous = process.env.TZ;
  process.env.TZ = "America/New_York";
  try {
    assert.throws(() => toInstant("2026-03-08T02:30"), /does not exist/);
    assert.throws(() => toInstant("2026-11-01T01:30"), /occurs twice/);
    assert.equal(toInstant("2026-11-01T01:30-04:00"), "2026-11-01T01:30-04:00");
    assert.equal(toInstant("2026-11-01T01:30-05:00"), "2026-11-01T01:30-05:00");
    assert.equal(toInstant("2026-11-01T03:30"), "2026-11-01T08:30:00.000Z");
  } finally {
    if (previous === undefined) delete process.env.TZ;
    else process.env.TZ = previous;
  }
});
test("reminders deduplicate by task and instant for session, not just task", () => {
  const task = { id: "1", reminder_at: "2026-01-01T00:00:00Z" } as Task;
  const seen = new Set<string>();
  assert.equal(newReminders([task, task], seen).length, 1);
  assert.equal(newReminders([task], seen).length, 0);
  assert.equal(
    newReminders([{ ...task, reminder_at: "2026-01-02T00:00:00Z" }], seen)
      .length,
    1,
  );
});

test("archived, completed and unknown-project reminders are never displayed", () => {
  const tasks = [
    { id: "inbox", project_id: null, completed: false },
    { id: "active", project_id: "active", completed: false },
    { id: "archived", project_id: "archived", completed: false },
    { id: "unknown", project_id: "unknown", completed: false },
    { id: "done", project_id: null, completed: true },
  ] as Task[];
  const projects = [
    { id: "active", archived: false },
    { id: "archived", archived: true },
  ] as import("../../../contracts/types").Project[];
  assert.deepEqual(
    eligibleReminders(tasks, projects).map((task) => task.id),
    ["inbox", "active"],
  );
});

test("account context is authenticated, excludes a selected owner and uses only named choices", async () => {
  const original = global.fetch;
  const id = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee";
  const context = {
    is_admin: true,
    users: [{ id, name: "Example owner" }],
  };
  let url = "";
  let options: RequestInit | undefined;
  global.fetch = (async (input, init) => {
    url = String(input);
    options = init;
    return new Response(JSON.stringify(context));
  }) as typeof fetch;
  try {
    const api = new Api(
      "https://example.test",
      async () => "test-token",
      "previous-owner",
      () => {
        throw new Error("GET must not allocate a mutation ID.");
      },
    );
    assert.deepEqual(await api.me(), context);
    assert.equal(url, "https://example.test/me");
    assert.equal(options?.method, "GET");
    assert.equal(
      (options?.headers as Record<string, string>).Authorization,
      "Bearer test-token",
    );
    context.is_admin = false;
    context.users = [];
    assert.deepEqual(await api.me(), { is_admin: false, users: [] });
  } finally {
    global.fetch = original;
  }
});

test("account context rejects malformed data and directories for standard users without an ID fallback", async () => {
  const original = global.fetch;
  const id = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee";
  const user = { id, name: "Example owner" };
  const invalid = [
    null,
    {},
    { is_admin: "true", users: [] },
    { is_admin: true, users: null },
    { is_admin: false, users: [user] },
    { is_admin: true, users: [null] },
    { is_admin: true, users: [{ ...user, id: "not-an-object-id" }] },
    { is_admin: true, users: [{ id }] },
    { is_admin: true, users: [{ ...user, name: "  " }] },
    { is_admin: true, users: [{ ...user, name: id }] },
    { is_admin: true, users: [{ ...user, name: "Example\nowner" }] },
    { is_admin: true, users: [user, { ...user, id: id.toUpperCase() }] },
  ];
  try {
    const api = new Api(
      "https://example.test",
      async () => "test-token",
      "",
      () => "unused",
    );
    for (const context of invalid) {
      global.fetch = (async () =>
        new Response(JSON.stringify(context))) as typeof fetch;
      await assert.rejects(() => api.me(), {
        message: "API returned an invalid account context.",
      });
    }
  } finally {
    global.fetch = original;
  }
});

test("account-context network, HTTP, JSON and configuration failures stay explicit", async () => {
  const original = global.fetch;
  try {
    const api = new Api(
      "https://example.test",
      async () => "test-token",
      "",
      () => "unused",
    );
    global.fetch = async () => {
      throw new TypeError("offline");
    };
    await assert.rejects(() => api.me(), /offline/);
    global.fetch = async () => new Response("Forbidden", { status: 403 });
    await assert.rejects(() => api.me(), /API 403/);
    global.fetch = async () => new Response("invalid JSON");
    await assert.rejects(() => api.me(), SyntaxError);
    const insecure = new Api(
      "http://example.test",
      async () => {
        assert.fail("Invalid configuration must fail before reading a token.");
      },
      "",
      () => "unused",
    );
    await assert.rejects(() => insecure.me(), /HTTPS/);
  } finally {
    global.fetch = original;
  }
});

test("API sends delegated token, owner, timezone and filters; handles 204", async () => {
  const original = global.fetch;
  const calls: { url: string; init?: RequestInit }[] = [];
  global.fetch = (async (input, init) => {
    calls.push({ url: String(input), init });
    return calls.length === 1
      ? new Response("[]", { status: 200 })
      : new Response(null, { status: 204 });
  }) as typeof fetch;
  try {
    const api = new Api(
      "https://example.test/",
      async () => "token",
      "owner id",
      () => "request-id",
    );
    await api.tasks("today", "America/New_York", {
      q: "milk & tea",
      completed: "false",
    });
    await api.deleteProject("a/b", true);
    const url = new URL(calls[0].url);
    assert.equal(url.pathname, "/tasks");
    assert.equal(url.searchParams.get("owner_id"), "owner id");
    assert.equal(url.searchParams.get("timezone"), "America/New_York");
    assert.equal(url.searchParams.get("q"), "milk & tea");
    assert.equal(url.searchParams.get("completed"), "false");
    assert.equal(
      (calls[0].init?.headers as Record<string, string>).Authorization,
      "Bearer token",
    );
    assert.match(calls[1].url, /\/projects\/a%2Fb/);
    assert.equal(calls[1].init?.method, "DELETE");
    assert.equal(
      (calls[1].init?.headers as Record<string, string>)["X-Request-ID"],
      "request-id",
    );
    assert.equal(
      (calls[1].init?.headers as Record<string, string>)[
        "X-Confirm-Destructive"
      ],
      "true",
    );
  } finally {
    global.fetch = original;
  }
});

test("uncertain mutation replays the same request ID and payload", async () => {
  const original = global.fetch;
  const calls: RequestInit[] = [];
  global.fetch = (async (_input, init) => {
    calls.push(init!);
    if (calls.length === 1) throw new TypeError("disconnected");
    return new Response('{"id":"created"}', { status: 201 });
  }) as typeof fetch;
  try {
    let counter = 0;
    const api = new Api(
      "https://example.test",
      async () => "token",
      "",
      () => `id-${++counter}`,
    );
    let failure: unknown;
    try {
      await api.createProject("First");
    } catch (e) {
      failure = e;
    }
    assert.ok(failure instanceof UncertainMutation);
    await failure.retry();
    assert.equal(counter, 1);
    assert.equal(
      (calls[0].headers as Record<string, string>)["X-Request-ID"],
      "id-1",
    );
    assert.deepEqual(calls[0], calls[1]);
    await assert.rejects(() => api.deleteTask("x", false), /confirmation/i);
  } finally {
    global.fetch = original;
  }
});
