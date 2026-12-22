#!/usr/bin/env python3
"""Read-only, sanitized Azure readiness checks. Never performs deployments."""
import argparse
from decimal import Decimal, InvalidOperation
import ipaddress
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import uuid

WINDOWS_AZ_PYTHON = r"C:\Program Files\Microsoft SDKs\Azure\CLI2\python.exe"
PROVIDERS = (
    "Microsoft.App", "Microsoft.ContainerRegistry", "Microsoft.DBforPostgreSQL",
    "Microsoft.ManagedIdentity", "Microsoft.OperationalInsights", "Microsoft.Insights",
    "Microsoft.KeyVault",
)


def result(check, status, reason, next_step, start):
    return {"check": check, "status": status, "reason": reason,
            "next_step": next_step, "elapsed_seconds": round(time.monotonic() - start, 3)}


def cli_prefix():
    if os.name == "nt" and Path(WINDOWS_AZ_PYTHON).is_file():
        return [WINDOWS_AZ_PYTHON, "-IBm", "azure.cli"]
    az = shutil.which("az")
    return [az] if az else None


def query(prefix, args, timeout):
    """Return sanitized error kinds; never return CLI stderr or exception text."""
    env = os.environ.copy()
    env.update(AZURE_EXTENSION_USE_DYNAMIC_INSTALL="no", AZURE_CORE_COLLECT_TELEMETRY="no")
    try:
        completed = subprocess.run(
            prefix + args + ["--output", "json", "--only-show-errors"],
            capture_output=True, text=True, timeout=timeout, env=env, check=False,
        )
        if completed.returncode:
            return None, "cli_error"
        try:
            return json.loads(completed.stdout), None
        except ValueError:
            return None, "json_error"
    except subprocess.TimeoutExpired:
        return None, "timeout"
    except OSError:
        return None, "execution_error"


def capabilities(payload):
    """CLI returns a list; direct ARM responses may wrap it in value."""
    if isinstance(payload, dict) and "value" in payload:
        if payload.get("nextLink"):
            return None
        payload = payload["value"]
    elif isinstance(payload, dict):
        payload = [payload]
    return payload if isinstance(payload, list) and payload and all(
        isinstance(item, dict) for item in payload) else None


def capability_status(item):
    # A missing status in this API is common. We only claim "listed", not capacity.
    status = item.get("status")
    if status is None or status in ("Available", "Default"):
        return "listed"
    if status == "Disabled":
        return "disabled"
    return "unknown"


def sku_entries(payload):
    caps = capabilities(payload)
    if caps is None:
        return None
    entries = []
    for cap in caps:
        editions = cap.get("supportedServerEditions")
        if not isinstance(editions, list) or not editions:
            return None
        for edition in editions:
            if (not isinstance(edition, dict) or not isinstance(edition.get("name"), str)
                    or not edition["name"] or not isinstance(edition.get("supportedServerSkus"), list)):
                return None
            for sku in edition["supportedServerSkus"]:
                if not isinstance(sku, dict) or not isinstance(sku.get("name"), str) or not sku["name"]:
                    return None
                entries.append((cap, edition, sku))
    return entries if entries else None


def listing_status(items):
    if not items:
        return "unknown"
    states = [capability_status(item) for item in items]
    if "disabled" in states:
        return "blocked"
    return "confirmed" if all(state == "listed" for state in states) else "unknown"


def sku_status(payload):
    entries = sku_entries(payload)
    if entries is None:
        return "unknown"
    matches = [(cap, edition, sku) for cap, edition, sku in entries
               if edition["name"].lower() == "burstable" and sku["name"].lower() == "standard_b1ms"]
    if not matches:
        if any(capability_status(cap) != "listed" or any(
                not edition["supportedServerSkus"] for edition in cap["supportedServerEditions"])
               for cap in capabilities(payload)):
            return "unknown"
        return "blocked"
    statuses = [listing_status(match) for match in matches]
    return "confirmed" if "confirmed" in statuses else "unknown" if "unknown" in statuses else "blocked"


def version_status(payload):
    caps = capabilities(payload)
    if caps is None:
        return "unknown"
    versions = []
    for cap in caps:
        items = cap.get("supportedServerVersions")
        if not isinstance(items, list) or not items:
            return "unknown"
        for version in items:
            if not isinstance(version, dict) or not isinstance(version.get("name"), str) or not version["name"]:
                return "unknown"
            versions.append((cap, version))
    matches = [(cap, version) for cap, version in versions if version["name"] == "17"]
    if not matches:
        if any(capability_status(cap) != "listed" for cap in caps):
            return "unknown"
        return "blocked"
    statuses = [listing_status(match) for match in matches]
    return "confirmed" if "confirmed" in statuses else "unknown" if "unknown" in statuses else "blocked"


def zone_status(payload, zone):
    if zone is None or zone == -1 or sku_status(payload) != "confirmed":
        return "unknown"
    entries = sku_entries(payload)
    matches = [(cap, edition, sku) for cap, edition, sku in entries
               if edition["name"].lower() == "burstable" and sku["name"].lower() == "standard_b1ms"
               and listing_status((cap, edition, sku)) == "confirmed"]
    zones = []
    for _, _, sku in matches:
        supported = sku.get("supportedZones")
        if not isinstance(supported, list) or not supported or any(
                not isinstance(item, str) or not item for item in supported):
            return "unknown"
        zones.extend(supported)
    return "confirmed" if str(zone) in zones else "blocked"


def canonical_id(value):
    if not isinstance(value, str):
        return None
    try:
        return str(uuid.UUID(value))
    except ValueError:
        return None


def principal_status(payload, expected):
    actual_id = canonical_id(payload.get("id")) if isinstance(payload, dict) else None
    expected_id = canonical_id(expected)
    if not actual_id or not expected_id:
        return "unknown"
    return "confirmed" if actual_id == expected_id else "blocked"


def target_status(payload, subscription_id, tenant_id):
    if not isinstance(payload, dict):
        return "unknown"
    actual_sub = canonical_id(payload.get("subscriptionId"))
    expected_sub = canonical_id(subscription_id)
    actual_tenant = canonical_id(payload.get("tenantId"))
    expected_tenant = canonical_id(tenant_id)
    if actual_sub and expected_sub and actual_sub != expected_sub:
        return "blocked"
    if actual_tenant and expected_tenant and actual_tenant != expected_tenant:
        return "blocked"
    if payload.get("state") in ("Disabled", "Deleted"):
        return "blocked"
    if not all((actual_sub, expected_sub, actual_tenant, expected_tenant)):
        return "unknown"
    return "confirmed" if payload.get("state") == "Enabled" else "unknown"


def usage_comparison(payload, metric, planned):
    """Compare one known metric only; incomplete/malformed/ambiguous data is unknown."""
    if planned is None:
        return "unknown", None
    if isinstance(payload, dict):
        if payload.get("nextLink"):
            return "unknown", None
        payload = payload.get("value")
    if not isinstance(payload, list) or not payload:
        return "unknown", None
    if any(not isinstance(item, dict) for item in payload):
        return "unknown", None
    matches = [item for item in payload if isinstance(item.get("name"), dict)
               and item["name"].get("value") == metric]
    if len(matches) != 1:
        return "unknown", None
    item = matches[0]
    current = item.get("currentValue", item.get("usage"))
    limit = item.get("limit")
    if (item.get("unit") != "Count" or any(
            isinstance(value, bool) or not isinstance(value, (int, float))
            for value in (current, limit, planned))):
        return "unknown", None
    if "currentValue" in item and "usage" in item and item["currentValue"] != item["usage"]:
        return "unknown", None
    try:
        current_d, planned_d, limit_d = (Decimal(str(value)) for value in (current, planned, limit))
    except InvalidOperation:
        return "unknown", None
    if any(not n.is_finite() or n < 0 for n in (current_d, planned_d, limit_d)):
        return "unknown", None
    measurements = {"current": current, "planned": planned, "limit": limit, "unit": "Count"}
    return ("confirmed" if current_d + planned_d <= limit_d else "blocked"), measurements


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subscription", default=os.environ.get("PREFLIGHT_SUBSCRIPTION"),
                        help="Subscription ID or name; may instead use PREFLIGHT_SUBSCRIPTION.")
    parser.add_argument("--location", required=True, help="Exact intended Azure region.")
    parser.add_argument("--tenant-id", default=os.environ.get("PREFLIGHT_EXPECTED_TENANT_ID"),
                        help="Expected tenant ID; may instead use PREFLIGHT_EXPECTED_TENANT_ID.")
    parser.add_argument("--principal-id", default=os.environ.get("PREFLIGHT_EXPECTED_PRINCIPAL_ID"),
                        help="Expected signed-in user object ID; may instead use PREFLIGHT_EXPECTED_PRINCIPAL_ID.")
    parser.add_argument("--resource-group", help="Existing target resource group; never printed.")
    parser.add_argument("--aca-environment", help="Existing Container Apps environment; requires --resource-group.")
    parser.add_argument("--postgres-zone", type=int, choices=(-1, 1, 2, 3),
                        help="Requested PG zone; -1 omits the zone in the AVM module.")
    parser.add_argument("--aca-planned-environments", type=int,
                        help="Number of additional managed environments planned in this region.")
    parser.add_argument("--aca-planned-consumption-cores", type=float,
                        help="Additional peak Consumption cores planned in the existing environment.")
    parser.add_argument("--timeout", type=int, default=30, help="Timeout per read-only query in seconds.")
    args = parser.parse_args(argv)
    if not args.subscription:
        parser.error("--subscription or PREFLIGHT_SUBSCRIPTION is required")
    if args.aca_environment and not args.resource_group:
        parser.error("--aca-environment requires --resource-group")
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    if args.aca_planned_environments is not None and args.aca_planned_environments < 0:
        parser.error("--aca-planned-environments must be nonnegative")
    if (args.aca_planned_consumption_cores is not None
            and (not math.isfinite(args.aca_planned_consumption_cores)
                 or args.aca_planned_consumption_cores < 0)):
        parser.error("--aca-planned-consumption-cores must be finite and nonnegative")
    start = time.monotonic()
    checks = []

    def add(name, status, reason, step, error=None, measurements=None):
        labels = {
            "timeout": "Read timed out.",
            "cli_error": "CLI returned an error.",
            "json_error": "CLI returned invalid JSON.",
            "execution_error": "CLI could not be executed.",
            "cli_unavailable": "CLI is unavailable.",
        }
        if status == "unknown" and error in labels:
            reason += " " + labels[error]
        item = result(name, status, reason, step, start)
        if measurements is not None:
            item["comparison"] = measurements
        checks.append(item)

    ip = os.environ.get("PREFLIGHT_OPERATOR_IPV4", "")
    try:
        parsed_ip = ipaddress.ip_address(ip)
        valid_ip = parsed_ip.version == 4 and parsed_ip.is_global and not parsed_ip.is_multicast
    except ValueError:
        valid_ip = False
    add("operator_ipv4", "confirmed" if valid_ip else "blocked",
        "A public IPv4 was supplied." if valid_ip else "Missing or non-public operator IPv4.",
        "Supply it securely to deployment." if valid_ip else "Set PREFLIGHT_OPERATOR_IPV4 to the approved public IPv4.")
    prefix = cli_prefix()
    if not prefix:
        add("azure_cli", "blocked", "Azure CLI was not found.", "Install Azure CLI.")
    else:
        add("azure_cli", "confirmed", "Azure CLI executable found.", "Continue read-only checks.")
    def read(cmd):
        return query(prefix, cmd, args.timeout) if prefix else (None, "cli_unavailable")

    account, account_error = read(["account", "show", "--subscription", args.subscription])
    account_id = account.get("id") if isinstance(account, dict) else None
    requested_id = canonical_id(args.subscription) or canonical_id(account_id)
    arm, arm_error = (read(["rest", "--method", "get", "--url",
                            f"/subscriptions/{requested_id}?api-version=2022-12-01",
                            "--subscription", args.subscription])
                      if requested_id else (None, account_error))
    target = target_status(arm, requested_id, args.tenant_id)
    target_reasons = {
        "confirmed": "A fresh ARM read matched the expected enabled subscription and tenant; region is not verified.",
        "blocked": "A fresh ARM read does not match the expected subscription or tenant, or the subscription is disabled.",
        "unknown": "Fresh subscription identity, expected tenant, state, or response could not be verified.",
    }
    add("target", target, target_reasons[target],
        "Verify the intended tenant, subscription, state and region before deployment.", arm_error)
    public_cloud = isinstance(account, dict) and account.get("environmentName") == "AzureCloud"
    graph, graph_error = (read(["rest", "--method", "get", "--url",
                                "https://graph.microsoft.com/v1.0/me?$select=id",
                                "--resource", "https://graph.microsoft.com/",
                                "--subscription", args.subscription])
                          if public_cloud else (None, account_error))
    principal = principal_status(graph, args.principal_id)
    principal_reasons = {
        "confirmed": "Fresh Graph /me matched the expected signed-in user; this does not establish permissions.",
        "blocked": "Fresh Graph /me did not match the expected signed-in user.",
        "unknown": "Graph /me, the expected user object ID, or the public-cloud context could not be verified.",
    }
    add("principal", principal, principal_reasons[principal],
        "Verify the expected user and tenant; service principals cannot use /me.", graph_error)
    group, group_error = (read(["group", "show", "--name", args.resource_group, "--subscription", args.subscription])
                          if args.resource_group else (None, None))
    group_name = group.get("name") if isinstance(group, dict) else None
    group_id = group.get("id") if isinstance(group, dict) else None
    account_id = requested_id
    group_confirmed = (args.resource_group and isinstance(group_name, str)
                       and group_name.casefold() == args.resource_group.casefold()
                       and isinstance(group_id, str) and isinstance(account_id, str)
                       and group_id.casefold() == (
                           f"/subscriptions/{account_id}/resourceGroups/{args.resource_group}".casefold()))
    add("target_resource_group", "confirmed" if group_confirmed else "unknown",
        "Target resource group read succeeded in the selected subscription." if group_confirmed else
        "Resource group was not specified or its read could not verify the target.",
        "Verify the existing resource group and deployment scope.", group_error)
    for namespace in PROVIDERS:
        data, error = read(["provider", "show", "--namespace", namespace, "--subscription", args.subscription])
        state = data.get("registrationState") if isinstance(data, dict) else None
        if state == "Registered":
            status, reason = "confirmed", "Provider registration is confirmed."
        elif state in ("NotRegistered", "Registering", "Unregistering"):
            status, reason = "blocked", "Provider is not fully registered."
        else:
            status, reason = "unknown", "Provider query failed or returned an unexpected response."
        add("provider:" + namespace, status, reason, "Have an authorized operator verify provider registration.", error)
    skus, sku_error = read(["postgres", "flexible-server", "list-skus", "--location", args.location,
                            "--subscription", args.subscription])
    status = sku_status(skus)
    reasons = {
        "confirmed": "Standard_B1ms appears in the regional SKU listing; this does not prove capacity.",
        "blocked": "Standard_B1ms is absent or disabled in a populated regional SKU listing.",
        "unknown": "SKU query failed or the response was incomplete or unrecognized.",
    }
    add("postgres_sku", status, reasons[status],
        "Verify the exact SKU and capacity; do not change SKU or region.", sku_error)
    version = version_status(skus)
    version_reasons = {
        "confirmed": "PostgreSQL 17 appears in the regional version listing, independently of SKU and capacity.",
        "blocked": "PostgreSQL 17 is absent or disabled in a populated regional version listing.",
        "unknown": "Version information is missing, incomplete, unrecognized, or the query failed.",
    }
    add("postgres_version", version, version_reasons[version],
        "Verify the combined PostgreSQL 17, B1ms, zone and subscription support before deployment.", sku_error)
    zone = zone_status(skus, args.postgres_zone)
    zone_reason = {
        "confirmed": "Selected zone appears in the B1ms zone listing; this does not prove capacity.",
        "blocked": "Selected zone is absent from a populated B1ms zone listing.",
        "unknown": "Zone was omitted or the available SKU zone information was empty, incomplete or unverified.",
    }
    add("postgres_zone", zone, zone_reason[zone],
        "Verify the requested zone; AVM uses -1 to omit it, not 0. Do not select a different zone automatically.",
        sku_error)
    regional_usage, usage_error = read(["containerapp", "list-usages", "--location", args.location,
                                        "--subscription", args.subscription])
    status, measures = usage_comparison(regional_usage, "ManagedEnvironmentCount",
                                        args.aca_planned_environments)
    region_reasons = {
        "confirmed": "Current plus planned additional managed environments fits this regional count limit.",
        "blocked": "Current plus planned additional managed environments exceeds this regional count limit.",
        "unknown": "The environment-count metric or planned increment was missing, ambiguous or unavailable.",
    }
    add("aca_regional_usage", status,
        region_reasons[status],
        "Review this quota and all other applicable limits; a fitting count does not establish capacity.",
        usage_error, measures)
    env_usage, env_error = (read(["containerapp", "env", "list-usages", "--name", args.aca_environment,
                                  "--resource-group", args.resource_group, "--subscription", args.subscription])
                            if args.aca_environment else (None, None))
    status, measures = usage_comparison(env_usage, "ManagedEnvironmentConsumptionCores",
                                        args.aca_planned_consumption_cores)
    env_reasons = {
        "confirmed": "Current plus planned additional Consumption cores fits this environment limit.",
        "blocked": "Current plus planned additional Consumption cores exceeds this environment limit.",
        "unknown": "The existing environment, Consumption-core metric or planned increment could not be verified.",
    }
    add("aca_environment_usage", status,
        env_reasons[status],
        "Review peak incremental cores and all other limits; a fitting value does not establish allocation.",
        env_error, measures)
    add("permissions_rbac", "unknown",
        "Read access does not prove deployment, role-assignment, Key Vault or bootstrap permissions.",
        "Have an authorized operator review effective RBAC and least-privilege scope separately.")
    add("policy", "unknown",
        "Applicable assignments, inherited policy, exemptions and deployment compliance were not evaluated.",
        "Have an authorized operator review Azure Policy and deployment requirements.")
    add("quota_capacity", "unknown",
        "Selected ACA comparisons do not establish other quotas, PostgreSQL quota, combined SKU/version/zone support or capacity.",
        "Verify service-specific subscription quotas and capacity without changing region or SKU.")
    add("aca_allocation", "unknown",
        "ACA quota headroom does not establish that the requested workload can be allocated.",
        "Confirm actual regional capacity and allocation separately.")
    add("cost", "unknown",
        "No authoritative price, usage forecast, budget, or total cost estimate was obtained.",
        "Estimate PG, storage, ACR, Container Apps, logs, insights, networking and other charges for the exact region.")
    add("identity_bootstrap_tls", "unknown",
        "Entra registrations, admin consent, database grants, image CA trust and secret access were not verified.",
        "Complete the separate operator bootstrap and application configuration checks.")
    add("application_readiness", "unknown",
        "Image availability, deployment, application startup and end-to-end authentication were not verified.",
        "After authorized deployment, test each app and its authenticated dependencies.")
    print(json.dumps({"checks": checks, "elapsed_seconds": round(time.monotonic() - start, 3)}, indent=2))
    return 2 if any(c["status"] == "blocked" for c in checks) else 1 if any(
        c["status"] == "unknown" for c in checks) else 0


if __name__ == "__main__":
    sys.exit(main())
