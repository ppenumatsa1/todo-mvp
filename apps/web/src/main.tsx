import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  InteractionRequiredAuthError,
  PublicClientApplication,
  type AccountInfo,
} from "@azure/msal-browser";
import { getConfig, type AppConfig } from "./config";
import { Workspace } from "./workspace";
import "./style.css";

function App() {
  const [state, setState] = useState<{
    config: AppConfig;
    msal: PublicClientApplication;
    account: AccountInfo | null;
  } | null>(null);
  const [error, setError] = useState("");
  const redirect = useRef<Promise<void> | null>(null);

  useEffect(() => {
    let active = true;
    async function init() {
      try {
        const config = getConfig();
        const msal = new PublicClientApplication({
          auth: {
            clientId: config.clientId,
            authority: `https://login.microsoftonline.com/${encodeURIComponent(config.tenantId)}`,
            redirectUri: config.redirectUri,
            postLogoutRedirectUri: config.postLogoutRedirectUri,
          },
          cache: { cacheLocation: "sessionStorage" },
        });
        await msal.initialize();
        const result = await msal.handleRedirectPromise();
        const account =
          result?.account ??
          msal.getActiveAccount() ??
          msal.getAllAccounts()[0] ??
          null;
        if (account) msal.setActiveAccount(account);
        if (active) setState({ config, msal, account });
      } catch (e) {
        if (active)
          setError(
            e instanceof Error
              ? e.message
              : "Authentication initialization failed.",
          );
      }
    }
    void init();
    return () => {
      active = false;
    };
  }, []);

  if (error)
    return (
      <main className="auth-page">
        <div className="auth-card">
          <h1>Unable to start</h1>
          <p role="alert">{error}</p>
        </div>
      </main>
    );
  if (!state)
    return (
      <main className="auth-page">
        <p role="status">Starting securely…</p>
      </main>
    );
  const { config, msal, account } = state;
  if (!account)
    return (
      <main className="auth-page">
        <div className="auth-card">
          <span className="brand-mark">✳</span>
          <p className="eyebrow">CLAWPILOT TASKS</p>
          <h1>Make space for what matters.</h1>
          <p>A calmer place for your tasks, projects, and plans.</p>
          <button
            className="primary"
            onClick={() =>
              void msal
                .loginRedirect({ scopes: config.apiScopes })
                .catch((e: unknown) =>
                  setError(e instanceof Error ? e.message : "Sign-in failed."),
                )
            }
          >
            Sign in with Microsoft <span aria-hidden="true">↗</span>
          </button>
        </div>
      </main>
    );
  async function getToken(): Promise<string> {
    try {
      const result = await msal.acquireTokenSilent({
        account: account!,
        scopes: config.apiScopes,
      });
      return result.accessToken;
    } catch (e) {
      if (e instanceof InteractionRequiredAuthError) {
        // Several initial requests can require interaction at once; start only one redirect.
        redirect.current ??= msal.acquireTokenRedirect({
          account: account!,
          scopes: config.apiScopes,
        });
        try {
          await redirect.current;
        } finally {
          redirect.current = null;
        }
        throw new Error("Redirecting to Microsoft to renew access.");
      }
      throw e;
    }
  }
  return (
    <Workspace
      key={account.homeAccountId}
      accountId={account.homeAccountId}
      username={account.name || account.username}
      getToken={getToken}
      apiBase={config.apiBaseUrl}
      onSignOut={() =>
        void msal
          .logoutRedirect({ account })
          .catch((e: unknown) =>
            setError(e instanceof Error ? e.message : "Sign-out failed."),
          )
      }
    />
  );
}

createRoot(document.getElementById("root")!).render(<App />);
