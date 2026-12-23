import React, {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import {
  Alert,
  AppState,
  Button,
  KeyboardAvoidingView,
  Platform,
  SafeAreaView,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import * as AuthSession from "expo-auth-session";
import * as WebBrowser from "expo-web-browser";
import * as Crypto from "expo-crypto";
import type {
  Priority,
  Project,
  Task,
  TaskInput,
  TaskView,
  UserContext,
} from "../../contracts/types";
import {
  Api,
  UncertainMutation,
  validateApiBaseUrl,
  type Filters,
} from "./src/api";
import {
  canSelectOwner,
  eligibleReminders,
  newReminders,
  preferredSignInBrowser,
  timezone,
  toInstant,
  validDateOnly,
  validTenantId,
} from "./src/logic";

WebBrowser.maybeCompleteAuthSession();

const tenant = process.env.EXPO_PUBLIC_ENTRA_TENANT_ID || "";
const clientId = process.env.EXPO_PUBLIC_ENTRA_CLIENT_ID || "";
const scope = process.env.EXPO_PUBLIC_API_SCOPE || "";
const baseUrl = process.env.EXPO_PUBLIC_API_BASE_URL || "";
const allowLocalHttp =
  __DEV__ && process.env.EXPO_PUBLIC_ALLOW_LOCAL_HTTP === "true";
const redirectUri = AuthSession.makeRedirectUri({
  native: "todomvp://auth",
  scheme: "todomvp",
  path: "auth",
});
const views: TaskView[] = ["all", "inbox", "today", "upcoming", "history"];
const priorities: Priority[] = ["low", "normal", "high"];
type Tokens = AuthSession.TokenResponse;
type Draft = {
  title: string;
  description: string;
  project_id: string;
  due_date: string;
  due_at: string;
  reminder_at: string;
  priority: Priority;
  labels: string;
};
const emptyDraft = (): Draft => ({
  title: "",
  description: "",
  project_id: "",
  due_date: "",
  due_at: "",
  reminder_at: "",
  priority: "normal",
  labels: "",
});
const message = (error: unknown) =>
  error instanceof Error ? error.message : String(error);

function Field({
  label,
  value,
  onChangeText,
  placeholder,
}: {
  label: string;
  value: string;
  onChangeText: (s: string) => void;
  placeholder?: string;
}) {
  return (
    <View style={styles.field}>
      <Text style={styles.label}>{label}</Text>
      <TextInput
        accessibilityLabel={label}
        value={value}
        onChangeText={onChangeText}
        placeholder={placeholder}
        autoCapitalize="none"
        style={styles.input}
      />
    </View>
  );
}
function Actions({ children }: { children: React.ReactNode }) {
  return <View style={styles.actions}>{children}</View>;
}
function confirm(title: string, text: string, action: () => void) {
  Alert.alert(title, text, [
    { text: "Cancel", style: "cancel" },
    { text: "Confirm", style: "destructive", onPress: action },
  ]);
}

export default function App() {
  const discovery = useMemo(
    () =>
      validTenantId(tenant)
        ? {
            authorizationEndpoint: `https://login.microsoftonline.com/${tenant}/oauth2/v2.0/authorize`,
            tokenEndpoint: `https://login.microsoftonline.com/${tenant}/oauth2/v2.0/token`,
          }
        : null,
    [],
  );
  const [request, , promptAsync] = AuthSession.useAuthRequest(
    {
      clientId,
      redirectUri,
      scopes: ["openid", "profile", "offline_access", scope].filter(Boolean),
      responseType: AuthSession.ResponseType.Code,
      usePKCE: true,
    },
    discovery,
  );
  const [signedIn, setSignedIn] = useState(false);
  const tokens = useRef<Tokens | null>(null);
  const refresh = useRef<Promise<Tokens> | null>(null);
  const [authBusy, setAuthBusy] = useState(false);
  const [owner, setOwner] = useState("");
  const [userContext, setUserContext] = useState<UserContext | null>(null);
  const [profileError, setProfileError] = useState("");
  const [profileBusy, setProfileBusy] = useState(false);
  const [profileRevision, setProfileRevision] = useState(0);
  const [view, setView] = useState<TaskView>("all");
  const [filter, setFilter] = useState<Filters>({});
  const [projects, setProjects] = useState<Project[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [revision, setRevision] = useState(0);
  const [error, setError] = useState("");
  const [projectName, setProjectName] = useState("");
  const [editingProject, setEditingProject] = useState<string | null>(null);
  const [editingTask, setEditingTask] = useState<string | null>(null);
  const [draft, setDraft] = useState<Draft>(emptyDraft);
  const [showTaskEditor, setShowTaskEditor] = useState(false);
  const [showFilters, setShowFilters] = useState(false);
  const seen = useRef(new Set<string>());
  const appActive = useRef(AppState.currentState === "active");
  const sessionId = useRef(0);
  const ownerScopeId = useRef(0);
  const mutationPending = useRef(false);
  const uncertainPending = useRef(false);
  const [mutationBusy, setMutationBusy] = useState(false);
  const [uncertain, setUncertain] = useState<{
    retry: () => Promise<unknown>;
    done?: () => void;
  } | null>(null);

  const token = useCallback(async () => {
    let current = tokens.current;
    if (!current) throw new Error("Please sign in again.");
    if (current.shouldRefresh()) {
      if (!current.refreshToken || !discovery?.tokenEndpoint)
        throw new Error("Your session expired. Please sign in again.");
      if (!refresh.current) {
        const session = sessionId.current;
        const previous = current;
        const operation = AuthSession.refreshAsync(
          { clientId, refreshToken: previous.refreshToken! },
          discovery,
        ).then((refreshed) => {
          if (sessionId.current !== session)
            throw new Error("Your session changed.");
          if (!refreshed.refreshToken)
            refreshed.refreshToken = previous.refreshToken;
          tokens.current = refreshed;
          return refreshed;
        });
        refresh.current = operation;
        void operation
          .finally(() => {
            if (refresh.current === operation) refresh.current = null;
          })
          .catch(() => {});
      }
      current = await refresh.current;
    }
    return current.accessToken;
  }, [discovery]);
  const api = useMemo(
    () =>
      new Api(baseUrl, token, owner, () => Crypto.randomUUID(), allowLocalHttp),
    [owner, token],
  );
  const profileApi = useMemo(
    () =>
      new Api(baseUrl, token, "", () => Crypto.randomUUID(), allowLocalHttp),
    [token],
  );

  const signIn = async () => {
    if (!validTenantId(tenant) || !clientId || !scope || !baseUrl) {
      setError(
        "Configure a tenant UUID and all EXPO_PUBLIC settings before signing in.",
      );
      return;
    }
    try {
      validateApiBaseUrl(baseUrl, allowLocalHttp);
    } catch (e) {
      setError(message(e));
      return;
    }
    if (!request || !discovery) return;
    setAuthBusy(true);
    setError("");
    try {
      let browserPackage: string | undefined;
      if (Platform.OS === "android") {
        try {
          const browsers =
            await WebBrowser.getCustomTabsSupportingBrowsersAsync();
          browserPackage = preferredSignInBrowser(browsers.browserPackages);
        } catch {
          Alert.alert(
            "Sign-in browser",
            "Could not check available sign-in browsers. Using your default browser.",
          );
          browserPackage = undefined;
        }
      }
      const result = await promptAsync({ browserPackage });
      if (result.type === "success") {
        if (!request.codeVerifier) throw new Error("PKCE verifier missing.");
        const response = await AuthSession.exchangeCodeAsync(
          {
            clientId,
            code: result.params.code,
            redirectUri,
            extraParams: { code_verifier: request.codeVerifier },
          },
          discovery,
        );
        tokens.current = response;
        sessionId.current++;
        ownerScopeId.current++;
        seen.current.clear();
        setOwner("");
        setUserContext(null);
        setProfileError("");
        setSignedIn(true);
      } else if (result.type === "error")
        throw new Error(result.error?.message || "Sign-in failed.");
    } catch (e) {
      setError(message(e));
    } finally {
      setAuthBusy(false);
    }
  };
  const signOut = () => {
    sessionId.current++;
    ownerScopeId.current++;
    tokens.current = null;
    refresh.current = null;
    seen.current.clear();
    setSignedIn(false);
    setOwner("");
    setUserContext(null);
    setProfileError("");
    setProfileBusy(false);
    setProfileRevision(0);
    setTasks([]);
    setProjects([]);
    setError("");
    setEditingTask(null);
    setShowTaskEditor(false);
    setDraft(emptyDraft());
    setEditingProject(null);
    setProjectName("");
    setFilter({});
    setView("all");
    setShowFilters(false);
    uncertainPending.current = false;
    setUncertain(null);
  };

  useEffect(() => {
    if (!signedIn) return;
    let live = true;
    const session = sessionId.current;
    setUserContext(null);
    setProfileError("");
    setProfileBusy(true);
    void profileApi
      .me()
      .then((context) => {
        if (live && session === sessionId.current) setUserContext(context);
      })
      .catch((e: unknown) => {
        if (live && session === sessionId.current) setProfileError(message(e));
      })
      .finally(() => {
        if (live && session === sessionId.current) setProfileBusy(false);
      });
    return () => {
      live = false;
    };
  }, [profileApi, signedIn, profileRevision]);

  useEffect(() => {
    if (!signedIn) return;
    let live = true;
    const scope = ownerScopeId.current;
    const fetchData = async () => {
      try {
        const [p, t] = await Promise.all([
          api.projects(),
          api.tasks(view, timezone(), filter),
        ]);
        if (live && scope === ownerScopeId.current) {
          setProjects(p);
          setTasks(t);
          setError("");
        }
      } catch (e) {
        if (live && scope === ownerScopeId.current) setError(message(e));
      }
    };
    void fetchData();
    return () => {
      live = false;
    };
  }, [api, signedIn, view, filter, revision]);

  useEffect(() => {
    if (!signedIn) return;
    let live = true;
    const scope = ownerScopeId.current;
    let pending = false;
    const poll = async () => {
      if (!appActive.current || pending) return;
      pending = true;
      try {
        const [due, currentProjects] = await Promise.all([
          api.reminders(),
          api.projects(),
        ]);
        if (live && scope === ownerScopeId.current && appActive.current) {
          const fresh = newReminders(
            eligibleReminders(due, currentProjects),
            seen.current,
          );
          if (fresh.length)
            Alert.alert("Reminders", fresh.map((t) => t.title).join("\n"));
        }
      } catch (e) {
        if (live && scope === ownerScopeId.current) setError(message(e));
      } finally {
        pending = false;
      }
    };
    void poll();
    const timer = setInterval(() => {
      void poll();
    }, 15000);
    const listener = AppState.addEventListener("change", (state) => {
      const resumed = state === "active" && !appActive.current;
      appActive.current = state === "active";
      if (resumed) {
        setRevision((r) => r + 1);
        void poll();
      }
    });
    return () => {
      live = false;
      clearInterval(timer);
      listener.remove();
    };
  }, [api, signedIn, revision]);

  const selectOwner = (nextOwner: string) => {
    if (mutationPending.current || uncertainPending.current) return;
    if (!canSelectOwner(userContext, nextOwner)) {
      setError("This user is not available for the current account.");
      return;
    }
    if (nextOwner === owner) return;
    ownerScopeId.current++;
    seen.current.clear();
    setOwner(nextOwner);
    setTasks([]);
    setProjects([]);
    setEditingTask(null);
    setShowTaskEditor(false);
    setDraft(emptyDraft());
    setEditingProject(null);
    setProjectName("");
    setFilter({});
  };
  const ownerLabel =
    userContext?.is_admin && owner
      ? userContext.users.find((user) => user.id === owner)?.name || "My tasks"
      : "My tasks";

  const mutate = async (
    fn: () => Promise<unknown>,
    done?: () => void,
    isRetry = false,
  ) => {
    if (mutationPending.current || (uncertainPending.current && !isRetry))
      return;
    mutationPending.current = true;
    setMutationBusy(true);
    const session = sessionId.current;
    try {
      await fn();
      if (session === sessionId.current) {
        done?.();
        uncertainPending.current = false;
        setUncertain(null);
        setError("");
        setRevision((r) => r + 1);
      }
    } catch (e) {
      if (session === sessionId.current) {
        if (e instanceof UncertainMutation) {
          uncertainPending.current = true;
          setUncertain({ retry: e.retry, done });
          setRevision((r) => r + 1);
        }
        setError(message(e));
      }
    } finally {
      mutationPending.current = false;
      setMutationBusy(false);
    }
  };
  const editTask = (task: Task) => {
    setEditingTask(task.id);
    setDraft({
      title: task.title,
      description: task.description || "",
      project_id: task.project_id || "",
      due_date: task.due_date || "",
      due_at: task.due_at || "",
      reminder_at: task.reminder_at || "",
      priority: task.priority,
      labels: task.labels.join(", "),
    });
    setShowTaskEditor(true);
  };
  const saveTask = () => {
    try {
      if (!draft.title.trim()) throw new Error("Title is required.");
      if (draft.due_date && !validDateOnly(draft.due_date))
        throw new Error("Due date must be a valid YYYY-MM-DD.");
      if (draft.due_date && draft.due_at)
        throw new Error("Use a due date OR a due time, not both.");
      const input: TaskInput = {
        title: draft.title.trim(),
        description: draft.description.trim() || null,
        project_id: draft.project_id || null,
        due_date: draft.due_date || null,
        due_at: draft.due_at ? toInstant(draft.due_at) : null,
        reminder_at: draft.reminder_at ? toInstant(draft.reminder_at) : null,
        priority: draft.priority,
        labels: draft.labels
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
      };
      void mutate(
        () =>
          editingTask
            ? api.updateTask(editingTask, input)
            : api.createTask(input),
        () => {
          setEditingTask(null);
          setDraft(emptyDraft());
          setShowTaskEditor(false);
        },
      );
    } catch (e) {
      setError(message(e));
    }
  };
  const setDraftField = (key: keyof Draft, value: string) =>
    setDraft((d) => ({ ...d, [key]: value }));
  const setFilterField = (key: keyof Filters, value: string) =>
    setFilter((f) => ({ ...f, [key]: value }));
  const projectLabel = (id: string | null) =>
    projects.find((p) => p.id === id)?.name ||
    (id ? "Unknown project" : "Inbox");

  return (
    <SafeAreaView style={styles.safe}>
      <KeyboardAvoidingView
        behavior={Platform.OS === "ios" ? "padding" : undefined}
        style={styles.safe}
      >
        <ScrollView
          keyboardShouldPersistTaps="handled"
          contentContainerStyle={styles.container}
        >
          <Text style={styles.heading}>TaskHarbor</Text>
          {!!error && (
            <Text accessibilityRole="alert" style={styles.error}>
              {error}
            </Text>
          )}
          {!!profileError && (
            <Text accessibilityRole="alert" style={styles.error}>
              {profileError}
            </Text>
          )}
          {uncertain && (
            <View style={styles.card}>
              <Text>
                A request may have completed. Check the refreshed list before
                retrying or dismissing it. Other edits are paused.
              </Text>
              <Actions>
                <Button
                  title="Retry same request"
                  onPress={() =>
                    void mutate(uncertain.retry, uncertain.done, true)
                  }
                />
                <Button
                  title="Dismiss after checking"
                  onPress={() =>
                    confirm(
                      "Dismiss uncertain request?",
                      "Only dismiss after checking server state. A later new operation uses a new request ID.",
                      () => {
                        uncertainPending.current = false;
                        setUncertain(null);
                        setError("");
                      },
                    )
                  }
                />
              </Actions>
            </View>
          )}
          {!signedIn ? (
            <>
              <Text>Sign in with your organization account.</Text>
              {(!validTenantId(tenant) || !clientId || !scope || !baseUrl) && (
                <Text style={styles.error}>
                  Configure a tenant UUID and all EXPO_PUBLIC settings before
                  signing in.
                </Text>
              )}
              <Button
                title={authBusy ? "Signing in…" : "Sign in"}
                disabled={authBusy || !request || !discovery}
                onPress={() => void signIn()}
              />
              <Text>Redirect: {redirectUri}</Text>
            </>
          ) : (
            <>
              <Actions>
                <Button
                  title="Refresh"
                  onPress={() => setRevision((r) => r + 1)}
                />
                <Button
                  title="Sign out"
                  disabled={mutationBusy}
                  onPress={() =>
                    uncertain
                      ? confirm(
                          "Sign out?",
                          "Signing out loses the pending request ID. Check server state first.",
                          signOut,
                        )
                      : signOut()
                  }
                />
              </Actions>
              {profileBusy && <Text>Loading account permissions…</Text>}
              {!!profileError && (
                <Button
                  title="Retry account permissions"
                  disabled={mutationBusy || !!uncertain}
                  onPress={() => setProfileRevision((r) => r + 1)}
                />
              )}
              {userContext?.is_admin && (
                <View style={styles.card}>
                  <Text style={styles.label}>View tasks for</Text>
                  <Actions>
                    <Button
                      title={`${owner === "" ? "✓ " : ""}My tasks`}
                      disabled={mutationBusy || !!uncertain}
                      onPress={() => selectOwner("")}
                    />
                    {userContext.users.map((user) => (
                      <Button
                        key={user.id}
                        title={`${owner === user.id ? "✓ " : ""}${user.name}`}
                        disabled={mutationBusy || !!uncertain}
                        onPress={() => selectOwner(user.id)}
                      />
                    ))}
                  </Actions>
                </View>
              )}
              <Text>
                {ownerLabel} · Time zone: {timezone()}
              </Text>
              <Text style={styles.section}>Projects</Text>
              <Field
                label={editingProject ? "Rename project" : "New project name"}
                value={projectName}
                onChangeText={setProjectName}
              />
              <Actions>
                <Button
                  title={editingProject ? "Save project" : "Add project"}
                  onPress={() => {
                    if (!projectName.trim()) {
                      setError("Project name is required.");
                      return;
                    }
                    void mutate(
                      () =>
                        editingProject
                          ? api.updateProject(editingProject, {
                              name: projectName.trim(),
                            })
                          : api.createProject(projectName.trim()),
                      () => {
                        setProjectName("");
                        setEditingProject(null);
                      },
                    );
                  }}
                />
                {editingProject && (
                  <Button
                    title="Cancel"
                    onPress={() => {
                      setEditingProject(null);
                      setProjectName("");
                    }}
                  />
                )}
              </Actions>
              {projects.map((p) => (
                <View key={p.id} style={styles.card}>
                  <Text style={styles.cardTitle}>
                    {p.name}
                    {p.archived ? " (archived)" : ""}
                  </Text>
                  <Actions>
                    <Button
                      title="Rename"
                      onPress={() => {
                        setEditingProject(p.id);
                        setProjectName(p.name);
                      }}
                    />
                    <Button
                      title={p.archived ? "Restore" : "Archive"}
                      onPress={() =>
                        confirm(
                          p.archived ? "Restore project?" : "Archive project?",
                          "Tasks in archived projects appear in history, not active views.",
                          () =>
                            void mutate(() =>
                              api.updateProject(p.id, {
                                archived: !p.archived,
                              }),
                            ),
                        )
                      }
                    />
                    <Button
                      title="Delete"
                      onPress={() =>
                        confirm(
                          "Delete project?",
                          "All its tasks, including completed tasks, will be moved to Inbox.",
                          () =>
                            void mutate(() => api.deleteProject(p.id, true)),
                        )
                      }
                    />
                  </Actions>
                </View>
              ))}
              <Text style={styles.section}>Tasks</Text>
              <Actions>
                {views.map((v) => (
                  <Button
                    key={v}
                    title={`${v === view ? "✓ " : ""}${v}`}
                    onPress={() => setView(v)}
                  />
                ))}
              </Actions>
              <Field
                label="Search tasks"
                value={filter.q || ""}
                onChangeText={(value) => setFilterField("q", value)}
              />
              <Actions>
                <Button
                  title={showFilters ? "Hide filters" : "Filters"}
                  onPress={() => setShowFilters(!showFilters)}
                />
                <Button title="Clear filters" onPress={() => setFilter({})} />
              </Actions>
              {showFilters && (
                <View>
                  <Field
                    label="Project ID or inbox"
                    value={filter.project_id || ""}
                    onChangeText={(v) => setFilterField("project_id", v)}
                  />
                  <Field
                    label="Label"
                    value={filter.label || ""}
                    onChangeText={(v) => setFilterField("label", v)}
                  />
                  <Field
                    label="Due from (YYYY-MM-DD)"
                    value={filter.due_from || ""}
                    onChangeText={(v) => setFilterField("due_from", v)}
                  />
                  <Field
                    label="Due to (YYYY-MM-DD)"
                    value={filter.due_to || ""}
                    onChangeText={(v) => setFilterField("due_to", v)}
                  />
                  <Text>Priority filter</Text>
                  <Actions>
                    {["", ...priorities].map((p) => (
                      <Button
                        key={p}
                        title={
                          (filter.priority || "") === p
                            ? `✓ ${p || "any"}`
                            : p || "any"
                        }
                        onPress={() => setFilterField("priority", p)}
                      />
                    ))}
                  </Actions>
                  <Text>Completion filter</Text>
                  <Actions>
                    {["", "true", "false"].map((c) => (
                      <Button
                        key={c}
                        title={`${(filter.completed || "") === c ? "✓ " : ""}${c === "" ? "any" : c === "true" ? "done" : "open"}`}
                        onPress={() => setFilterField("completed", c)}
                      />
                    ))}
                  </Actions>
                </View>
              )}
              <Button
                title="New task"
                onPress={() => {
                  setEditingTask(null);
                  setDraft(emptyDraft());
                  setShowTaskEditor(true);
                }}
              />
              {showTaskEditor && (
                <View style={styles.card}>
                  <Text style={styles.cardTitle}>
                    {editingTask ? "Edit task" : "New task"}
                  </Text>
                  <Field
                    label="Title"
                    value={draft.title}
                    onChangeText={(v) => setDraftField("title", v)}
                  />
                  <Field
                    label="Description"
                    value={draft.description}
                    onChangeText={(v) => setDraftField("description", v)}
                  />
                  <Text>Project: {projectLabel(draft.project_id || null)}</Text>
                  <Actions>
                    <Button
                      title="Inbox"
                      onPress={() => setDraftField("project_id", "")}
                    />
                    {projects
                      .filter((p) => !p.archived || p.id === draft.project_id)
                      .map((p) => (
                        <Button
                          key={p.id}
                          title={p.name + (p.archived ? " (archived)" : "")}
                          onPress={() => setDraftField("project_id", p.id)}
                        />
                      ))}
                  </Actions>
                  <Field
                    label="Due date (YYYY-MM-DD)"
                    value={draft.due_date}
                    onChangeText={(v) => setDraftField("due_date", v)}
                  />
                  <Field
                    label="Due time (local YYYY-MM-DDTHH:mm or with offset)"
                    value={draft.due_at}
                    onChangeText={(v) => setDraftField("due_at", v)}
                  />
                  <Field
                    label="Reminder (local YYYY-MM-DDTHH:mm or with offset)"
                    value={draft.reminder_at}
                    onChangeText={(v) => setDraftField("reminder_at", v)}
                  />
                  <Text>Priority</Text>
                  <Actions>
                    {priorities.map((p) => (
                      <Button
                        key={p}
                        title={`${p === draft.priority ? "✓ " : ""}${p}`}
                        onPress={() => setDraftField("priority", p)}
                      />
                    ))}
                  </Actions>
                  <Field
                    label="Labels (comma separated)"
                    value={draft.labels}
                    onChangeText={(v) => setDraftField("labels", v)}
                  />
                  <Actions>
                    <Button title="Save task" onPress={saveTask} />
                    <Button
                      title="Cancel"
                      onPress={() => {
                        setShowTaskEditor(false);
                        setEditingTask(null);
                      }}
                    />
                  </Actions>
                </View>
              )}
              {tasks.length === 0 && <Text>No tasks in this view.</Text>}
              {tasks.map((t) => (
                <View key={t.id} style={styles.card}>
                  <Text style={styles.cardTitle}>
                    {t.completed ? "✓ " : ""}
                    {t.title}
                  </Text>
                  <Text>
                    {projectLabel(t.project_id)} · {t.priority}
                    {t.labels.length ? ` · ${t.labels.join(", ")}` : ""}
                  </Text>
                  {!!t.description && <Text>{t.description}</Text>}
                  {!!t.due_date && <Text>Due {t.due_date} (date only)</Text>}
                  {!!t.due_at && (
                    <Text>Due {new Date(t.due_at).toLocaleString()}</Text>
                  )}
                  {!!t.reminder_at && (
                    <Text>
                      Reminder {new Date(t.reminder_at).toLocaleString()}
                    </Text>
                  )}
                  <Actions>
                    <Button
                      title={t.completed ? "Reopen" : "Complete"}
                      onPress={() =>
                        void mutate(() =>
                          api.updateTask(t.id, { completed: !t.completed }),
                        )
                      }
                    />
                    <Button title="Edit" onPress={() => editTask(t)} />
                    <Button
                      title="Delete"
                      onPress={() =>
                        confirm(
                          "Delete task?",
                          "This cannot be undone.",
                          () => void mutate(() => api.deleteTask(t.id, true)),
                        )
                      }
                    />
                  </Actions>
                </View>
              ))}
            </>
          )}
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: "#f6f7fb" },
  container: { padding: 16, gap: 10, paddingBottom: 48 },
  heading: { fontSize: 28, fontWeight: "700" },
  section: { fontSize: 22, fontWeight: "700", marginTop: 16 },
  card: { backgroundColor: "white", borderRadius: 8, padding: 12, gap: 8 },
  cardTitle: { fontSize: 17, fontWeight: "600" },
  field: { gap: 4 },
  label: { fontWeight: "500" },
  input: {
    borderWidth: 1,
    borderColor: "#8b91a1",
    backgroundColor: "white",
    borderRadius: 6,
    padding: 9,
    color: "#111",
  },
  actions: { flexDirection: "row", flexWrap: "wrap", gap: 4 },
  error: { color: "#a40000" },
});
