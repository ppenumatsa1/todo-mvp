export interface AppConfig {
  tenantId: string;
  clientId: string;
  apiBaseUrl: string;
  apiScopes: string[];
  redirectUri: string;
  postLogoutRedirectUri: string;
}
declare global {
  interface Window {
    APP_CONFIG?: AppConfig;
  }
}

export function getConfig(): AppConfig {
  const config = window.APP_CONFIG;
  if (
    !config?.tenantId ||
    !config.clientId ||
    !config.apiBaseUrl ||
    !config.apiScopes?.length ||
    config.apiScopes.some((scope) => !scope.trim()) ||
    !config.redirectUri ||
    !config.postLogoutRedirectUri
  ) {
    throw new Error(
      "Configure tenantId, clientId, apiBaseUrl, apiScopes and redirect URIs in /config.js.",
    );
  }
  const apiUrl = new URL(config.apiBaseUrl, window.location.origin);
  if (!["http:", "https:"].includes(apiUrl.protocol))
    throw new Error("API URL must use HTTP or HTTPS.");
  if (
    apiUrl.protocol === "http:" &&
    !["localhost", "127.0.0.1", "[::1]"].includes(apiUrl.hostname)
  ) {
    throw new Error(
      "API URL must use HTTPS except on loopback development hosts.",
    );
  }
  return { ...config, apiBaseUrl: apiUrl.href.replace(/\/+$/, "") };
}
