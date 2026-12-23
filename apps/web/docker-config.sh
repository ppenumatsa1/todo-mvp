#!/bin/sh
set -eu
# Public values only. jq encodes all values as JSON, never shell-evaluated JavaScript.
jq -nr \
  --arg tenant "${PUBLIC_ENTRA_TENANT_ID:-}" \
  --arg client "${PUBLIC_ENTRA_CLIENT_ID:-}" \
  --arg api "${PUBLIC_API_BASE_URL:-}" \
  --arg scopes "${PUBLIC_API_SCOPES:-}" \
  --arg redirect "${PUBLIC_REDIRECT_URI:-}" \
  --arg logout "${PUBLIC_POST_LOGOUT_REDIRECT_URI:-}" \
  '"window.APP_CONFIG = " + ({tenantId:$tenant, clientId:$client, apiBaseUrl:$api, apiScopes:($scopes | split(",") | map(gsub("^\\s+|\\s+$";"")) | map(select(length > 0))), redirectUri:$redirect, postLogoutRedirectUri:$logout} | tojson) + "; window.APP_CONFIG.redirectUri ||= window.location.origin + \"/\"; window.APP_CONFIG.postLogoutRedirectUri ||= window.location.origin + \"/\";"' \
  | cp /dev/stdin /usr/share/nginx/html/config.js
