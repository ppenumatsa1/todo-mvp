import { afterEach, describe, expect, it } from "vitest";
import { getConfig, type AppConfig } from "./config";

const config: AppConfig = {
  tenantId: "tenant",
  clientId: "client",
  apiBaseUrl: "https://api.example.test",
  apiScopes: ["api://api/access_as_user"],
  redirectUri: "http://localhost:5173/",
  postLogoutRedirectUri: "http://localhost:5173/",
};

afterEach(() => {
  delete window.APP_CONFIG;
});

describe("API URL transport", () => {
  it("accepts HTTPS API hosts", () => {
    window.APP_CONFIG = config;
    expect(getConfig().apiBaseUrl).toBe("https://api.example.test");
  });

  it.each([
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "http://[::1]:8000",
  ])("accepts explicit loopback development host %s", (apiBaseUrl) => {
    window.APP_CONFIG = { ...config, apiBaseUrl };
    expect(getConfig().apiBaseUrl).toBe(apiBaseUrl);
  });

  it.each([
    "http://api.example.test",
    "http://localhost.example.test",
    "http://192.168.1.1",
  ])("rejects cleartext for non-loopback host %s", (apiBaseUrl) => {
    window.APP_CONFIG = { ...config, apiBaseUrl };
    expect(() => getConfig()).toThrow("must use HTTPS");
  });
});
