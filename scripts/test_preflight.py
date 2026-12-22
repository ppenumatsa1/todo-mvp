"""Synthetic, offline preflight tests; no Azure or Graph calls."""
import contextlib
import io
import json
import os
from pathlib import Path
import re
import unittest
from unittest.mock import patch

import preflight


class FoundationCostDefaultsTests(unittest.TestCase):
    def test_postgres_cost_sensitive_settings_are_explicit(self):
        source = (Path(__file__).resolve().parents[1] / "infra" / "main.bicep").read_text(encoding="utf-8")
        module = source.split("module postgres ", 1)[1].split("// Native child resources", 1)[0]
        for expression in (
            r"\bstorageSizeGB:\s*32\b",
            r"\bautoGrow:\s*'Disabled'",
            r"\bhighAvailability:\s*'Disabled'",
            r"\bgeoRedundantBackup:\s*'Disabled'",
            r"\benableAdvancedThreatProtection:\s*true\b",
            r"\bserverThreatProtection:\s*'Disabled'",
        ):
            self.assertRegex(module, re.compile(expression))

    def test_mcp_certificate_avoids_nonsecure_nested_module_parameter(self):
        source = (Path(__file__).resolve().parents[1] / "infra" / "main.bicep").read_text(encoding="utf-8")
        self.assertRegex(source, r"@secure\(\)\s*param mcpCertificatePem string")
        self.assertEqual(source.count("mcpCertificatePem"), 2)
        self.assertRegex(source, r"resource mcp 'Microsoft\.App/containerApps@[^']+'")
        self.assertRegex(source, r"name:\s*'mcp-certificate'\s+value:\s*mcpCertificatePem")
        self.assertIn("mountPath: '/mnt/credentials'", source)
        self.assertIn("path: 'client.pem'", source)
        for forbidden in ("keyVaultName", "mcpCertificateSecretName", "keyVaultUrl", "module vault "):
            self.assertNotIn(forbidden, source)


class PreflightTests(unittest.TestCase):
    def test_sku_shapes(self):
        # Azure CLI returns a list of capability objects, not a single object.
        valid = [{"supportedServerEditions": [
            {"name": "Burstable", "supportedServerSkus": [
                {"name": "Standard_B1ms", "supportedZones": []}]}],
            "supportedServerVersions": [{"name": "16"}, {"name": "17"}]}]
        for payload in (valid, valid[0], {"value": valid}):
            self.assertEqual(preflight.sku_status(payload), "confirmed")
            self.assertEqual(preflight.version_status(payload), "confirmed")
            self.assertEqual(preflight.zone_status(payload, 1), "unknown")
            self.assertEqual(preflight.zone_status(payload, -1), "unknown")
        valid[0]["supportedServerEditions"][0]["supportedServerSkus"][0]["supportedZones"] = ["1", "2"]
        self.assertEqual(preflight.zone_status(valid, 1), "confirmed")
        self.assertEqual(preflight.zone_status(valid, 3), "blocked")
        valid[0]["supportedServerEditions"][0]["supportedServerSkus"][0]["status"] = "Disabled"
        self.assertEqual(preflight.sku_status(valid), "blocked")
        self.assertEqual(preflight.zone_status(valid, 1), "unknown")
        valid[0]["supportedServerEditions"][0]["supportedServerSkus"][0].pop("status")
        valid[0]["supportedServerEditions"][0]["supportedServerSkus"][0]["name"] = "Standard_B2s"
        self.assertEqual(preflight.sku_status(valid), "blocked")
        valid[0]["supportedServerVersions"][1]["status"] = "Disabled"
        self.assertEqual(preflight.version_status(valid), "blocked")
        incomplete = [{"supportedServerEditions": [
            {"name": "Burstable", "supportedServerSkus": []},
            {"name": "GeneralPurpose", "supportedServerSkus": [{"name": "Standard_D2s_v3"}]}]}]
        self.assertEqual(preflight.sku_status(incomplete), "unknown")
        for payload in (None, [], {}, {"value": valid, "nextLink": "not-fetched"},
                        {"supportedServerEditions": []},
                        [{"supportedServerEditions": [{"name": "Burstable", "supportedServerSkus": []}]}],
                        [{"supportedServerEditions": [{"name": "Burstable", "supportedServerSkus": [{}]}]}]):
            self.assertEqual(preflight.sku_status(payload), "unknown")

    def test_usage_and_version_unknowns(self):
        usage = {"value": [{"name": {"value": "ManagedEnvironmentCount"},
                            "currentValue": 2, "limit": 10, "unit": "Count"}]}
        self.assertEqual(preflight.usage_comparison(usage, "ManagedEnvironmentCount", 8)[0], "confirmed")
        self.assertEqual(preflight.usage_comparison(usage, "ManagedEnvironmentCount", 9)[0], "blocked")
        for payload in (None, [], {}, {"value": []}, {"value": [{}]},
                        {"value": usage["value"], "nextLink": "not-fetched"}):
            self.assertEqual(preflight.usage_comparison(payload, "ManagedEnvironmentCount", 1)[0], "unknown")
        for payload in (None, [], [{}], [{"supportedServerVersions": []}],
                        [{"supportedServerVersions": [{}]}]):
            self.assertEqual(preflight.version_status(payload), "unknown")
        self.assertEqual(preflight.version_status([{"supportedServerVersions": [{"name": "16"}]}]), "blocked")
        self.assertEqual(preflight.version_status([
            {"supportedServerVersions": [{"name": "17", "status": "Visible"}]}]), "unknown")

    def test_usage_comparisons_are_metric_specific(self):
        metric = "ManagedEnvironmentConsumptionCores"
        def row(**changes):
            return {"name": {"value": metric}, "unit": "Count", "currentValue": 0.5,
                    "limit": 1.25, **changes}
        self.assertEqual(preflight.usage_comparison([row()], metric, 0.75)[0], "confirmed")
        self.assertEqual(preflight.usage_comparison([row()], metric, 0.76)[0], "blocked")
        self.assertEqual(preflight.usage_comparison([row()], metric, None)[0], "unknown")
        self.assertEqual(preflight.usage_comparison([row(name={"value": "Other"})], metric, 1)[0], "unknown")
        self.assertEqual(preflight.usage_comparison([row(), row()], metric, 1)[0], "unknown")
        self.assertEqual(preflight.usage_comparison([row(unit="Bytes")], metric, 1)[0], "unknown")
        self.assertEqual(preflight.usage_comparison([row(currentValue=None)], metric, 1)[0], "unknown")
        self.assertEqual(preflight.usage_comparison([row(currentValue=float("nan"))], metric, 1)[0], "unknown")
        self.assertEqual(preflight.usage_comparison([row(usage=0.6)], metric, 1)[0], "unknown")
        older = row()
        older["usage"] = older.pop("currentValue")
        self.assertEqual(preflight.usage_comparison([older], metric, 0.75)[0], "confirmed")
        self.assertEqual(preflight.usage_comparison([row(limit=0, currentValue=0)], metric, 1)[0], "blocked")

    def test_fresh_identity_comparisons(self):
        sub = "11111111-1111-4111-8111-111111111111"
        tenant = "22222222-2222-4222-8222-222222222222"
        user = "33333333-3333-4333-8333-333333333333"
        other = "44444444-4444-4444-8444-444444444444"
        arm = {"subscriptionId": sub, "tenantId": tenant, "state": "Enabled"}
        self.assertEqual(preflight.target_status(arm, sub, tenant), "confirmed")
        self.assertEqual(preflight.target_status(arm, sub, other), "blocked")
        self.assertEqual(preflight.target_status(arm, other, tenant), "blocked")
        self.assertEqual(preflight.target_status(arm, sub, None), "unknown")
        self.assertEqual(preflight.target_status({**arm, "state": "Disabled"}, sub, tenant), "blocked")
        self.assertEqual(preflight.target_status({**arm, "state": "unexpected"}, sub, tenant), "unknown")
        self.assertEqual(preflight.principal_status({"id": user}, user), "confirmed")
        self.assertEqual(preflight.principal_status({"id": user}, other), "blocked")
        self.assertEqual(preflight.principal_status({"id": user}, None), "unknown")
        self.assertEqual(preflight.principal_status({"id": "bad"}, user), "unknown")

    def test_graph_me_failure_does_not_confirm_or_block_principal(self):
        sub = "11111111-1111-4111-8111-111111111111"
        tenant = "22222222-2222-4222-8222-222222222222"
        user = "33333333-3333-4333-8333-333333333333"
        def fake_query(prefix, args, timeout):
            if args[:2] == ["account", "show"]:
                return {"id": sub, "environmentName": "AzureCloud"}, None
            if args[:4] == ["rest", "--method", "get", "--url"] and args[4].startswith("/subscriptions/"):
                return {"subscriptionId": sub, "tenantId": tenant, "state": "Enabled"}, None
            return None, "cli_error"

        output = io.StringIO()
        env = {"PREFLIGHT_OPERATOR_IPV4": "8.8.8.8", "PREFLIGHT_SUBSCRIPTION": sub,
               "PREFLIGHT_EXPECTED_TENANT_ID": tenant, "PREFLIGHT_EXPECTED_PRINCIPAL_ID": user}
        with patch.dict(os.environ, env), patch.object(preflight, "cli_prefix", return_value=["fake"]), \
             patch.object(preflight, "query", side_effect=fake_query), contextlib.redirect_stdout(output):
            preflight.main(["--location", "region"])
        checks = {item["check"]: item for item in json.loads(output.getvalue())["checks"]}
        self.assertEqual(checks["target"]["status"], "confirmed")
        self.assertEqual(checks["principal"]["status"], "unknown")
        self.assertIn("CLI returned an error", checks["principal"]["reason"])

    def test_sanitized_error_kinds_in_report(self):
        labels = {"timeout": "Read timed out.", "cli_error": "CLI returned an error.",
                  "json_error": "CLI returned invalid JSON.", "execution_error": "CLI could not be executed."}
        for error, label in labels.items():
            output = io.StringIO()
            with self.subTest(error=error), \
                 patch.dict(os.environ, {"PREFLIGHT_OPERATOR_IPV4": "8.8.8.8"}), \
                 patch.object(preflight, "cli_prefix", return_value=["fake"]), \
                 patch.object(preflight, "query", return_value=(None, error)), \
                 contextlib.redirect_stdout(output):
                preflight.main(["--subscription", "private-subscription", "--location", "private-region"])
            data = {c["check"]: c for c in json.loads(output.getvalue())["checks"]}
            self.assertEqual(data["postgres_sku"]["status"], "unknown")
            self.assertIn(label, data["postgres_sku"]["reason"])
            self.assertIn(label, data["aca_regional_usage"]["reason"])
            self.assertNotIn("private-subscription", output.getvalue())
            self.assertNotIn("private-region", output.getvalue())

    def test_errors_are_unknown_and_sanitized(self):
        output = io.StringIO()
        with patch.dict(os.environ, {"PREFLIGHT_OPERATOR_IPV4": "8.8.8.8"}), \
             patch.object(preflight, "cli_prefix", return_value=["fake"]), \
             patch.object(preflight, "query", return_value=(None, "cli_error")), \
             contextlib.redirect_stdout(output):
            code = preflight.main(["--subscription", "sensitive-subscription", "--location", "region"])
        report = json.loads(output.getvalue())
        self.assertEqual(code, 1)
        self.assertNotIn("sensitive-subscription", output.getvalue())
        self.assertNotIn("8.8.8.8", output.getvalue())
        self.assertEqual(next(c for c in report["checks"] if c["check"] == "postgres_sku")["status"], "unknown")
        self.assertIn("CLI returned an error", next(
            c for c in report["checks"] if c["check"] == "postgres_sku")["reason"])
        self.assertTrue(all(c["status"] != "blocked" for c in report["checks"]))

    def test_cli_failure_and_timeout_are_not_success(self):
        with patch.object(preflight.subprocess, "run", side_effect=preflight.subprocess.TimeoutExpired("az", 1)):
            self.assertEqual(preflight.query(["az"], ["account", "show"], 1), (None, "timeout"))
        with patch.object(preflight.subprocess, "run", side_effect=OSError("sensitive exception")):
            self.assertEqual(preflight.query(["az"], ["account", "show"], 1), (None, "execution_error"))
        with patch.object(preflight.subprocess, "run") as run:
            run.return_value.returncode = 1
            run.return_value.stdout = '{"supportedServerEditions":[]}'
            self.assertEqual(preflight.query(["az"], ["account", "show"], 1), (None, "cli_error"))
            run.return_value.returncode = 0
            run.return_value.stdout = "sensitive invalid JSON"
            self.assertEqual(preflight.query(["az"], ["account", "show"], 1), (None, "json_error"))

    def test_only_read_commands_are_requested(self):
        calls = []

        def fake_query(prefix, args, timeout):
            calls.append(args)
            return None, "cli_error"

        with patch.dict(os.environ, {"PREFLIGHT_OPERATOR_IPV4": "8.8.8.8"}), \
             patch.object(preflight, "cli_prefix", return_value=["fake"]), \
             patch.object(preflight, "query", side_effect=fake_query), \
             contextlib.redirect_stdout(io.StringIO()):
            preflight.main(["--subscription", "x", "--location", "y"])
        self.assertEqual(len(calls), len(preflight.PROVIDERS) + 3)
        self.assertEqual(calls[0][:2], ["account", "show"])
        self.assertTrue(all(call[:2] == ["provider", "show"] for call in calls[1:-2]))
        self.assertEqual(calls[-2][:3], ["postgres", "flexible-server", "list-skus"])
        self.assertEqual(calls[-1][:2], ["containerapp", "list-usages"])

    def test_optional_reads_and_sanitized_categories(self):
        calls = []
        sub_id = "11111111-1111-4111-8111-111111111111"
        tenant_id = "22222222-2222-4222-8222-222222222222"

        def fake_query(prefix, args, timeout):
            calls.append(args)
            if args[:2] == ["account", "show"]:
                return {"id": sub_id, "tenantId": tenant_id, "user": {"name": "private-user"}}, None
            if args[:2] == ["group", "show"]:
                return {"name": "private-rg", "id": f"/subscriptions/{sub_id}/resourceGroups/private-rg"}, None
            if args[:3] == ["containerapp", "env", "list-usages"]:
                return {"value": [{"name": {"value": "ManagedEnvironmentConsumptionCores"},
                                   "currentValue": 1, "limit": 3, "unit": "Count"}]}, None
            return None, "timeout"

        output = io.StringIO()
        with patch.dict(os.environ, {"PREFLIGHT_OPERATOR_IPV4": "8.8.8.8"}), \
             patch.object(preflight, "cli_prefix", return_value=["fake"]), \
             patch.object(preflight, "query", side_effect=fake_query), contextlib.redirect_stdout(output):
            preflight.main(["--subscription", sub_id, "--tenant-id", tenant_id,
                            "--resource-group", "private-rg", "--aca-environment", "private-env",
                            "--aca-planned-consumption-cores", "0.75",
                            "--location", "private-location", "--postgres-zone=-1"])
        text = output.getvalue()
        checks = {item["check"]: item["status"] for item in json.loads(text)["checks"]}
        self.assertEqual(checks["target_resource_group"], "confirmed")
        self.assertEqual(checks["aca_environment_usage"], "confirmed")
        for name in ("principal", "target", "permissions_rbac", "policy", "quota_capacity", "cost"):
            self.assertEqual(checks[name], "unknown")
        for private in (sub_id, tenant_id, "private-rg", "private-env", "private-location",
                        "private-user", "8.8.8.8"):
            self.assertNotIn(private, text)
        self.assertTrue(any(c[:2] == ["group", "show"] for c in calls))
        self.assertTrue(any(c[:3] == ["containerapp", "env", "list-usages"] for c in calls))

    def test_fresh_reads_and_planned_quota_are_sanitized_and_read_only(self):
        sub = "11111111-1111-4111-8111-111111111111"
        tenant = "22222222-2222-4222-8222-222222222222"
        user = "33333333-3333-4333-8333-333333333333"
        calls = []

        def fake_query(prefix, args, timeout):
            calls.append(args)
            if args[:2] == ["account", "show"]:
                return {"id": sub, "tenantId": tenant, "environmentName": "AzureCloud"}, None
            if args[:4] == ["rest", "--method", "get", "--url"]:
                if args[4].startswith("https://graph.microsoft.com/"):
                    return {"id": user}, None
                return {"subscriptionId": sub, "tenantId": tenant, "state": "Enabled"}, None
            if args[:2] == ["containerapp", "list-usages"]:
                return {"value": [{"name": {"value": "ManagedEnvironmentCount"},
                                   "currentValue": 2, "limit": 3, "unit": "Count"}]}, None
            if args[:3] == ["containerapp", "env", "list-usages"]:
                return {"value": [{"name": {"value": "ManagedEnvironmentConsumptionCores"},
                                   "usage": 0.5, "limit": 1, "unit": "Count"}]}, None
            return None, "timeout"

        output = io.StringIO()
        env = {"PREFLIGHT_OPERATOR_IPV4": "8.8.8.8", "PREFLIGHT_SUBSCRIPTION": sub,
               "PREFLIGHT_EXPECTED_TENANT_ID": tenant, "PREFLIGHT_EXPECTED_PRINCIPAL_ID": user}
        with patch.dict(os.environ, env), patch.object(preflight, "cli_prefix", return_value=["fake"]), \
             patch.object(preflight, "query", side_effect=fake_query), contextlib.redirect_stdout(output):
            code = preflight.main(["--location", "private-region", "--resource-group", "private-group",
                                   "--aca-environment", "private-env", "--aca-planned-environments", "1",
                                   "--aca-planned-consumption-cores", "0.75"])
        checks = {item["check"]: item for item in json.loads(output.getvalue())["checks"]}
        self.assertEqual(code, 2)
        self.assertEqual(checks["target"]["status"], "confirmed")
        self.assertEqual(checks["principal"]["status"], "confirmed")
        self.assertEqual(checks["aca_regional_usage"]["status"], "confirmed")
        self.assertEqual(checks["aca_environment_usage"]["status"], "blocked")
        self.assertEqual(checks["aca_environment_usage"]["comparison"]["planned"], 0.75)
        self.assertEqual(checks["quota_capacity"]["status"], "unknown")
        self.assertEqual(checks["aca_allocation"]["status"], "unknown")
        rest_calls = [call for call in calls if call[0] == "rest"]
        self.assertEqual(len(rest_calls), 2)
        self.assertTrue(all(call[1:4] == ["--method", "get", "--url"] for call in rest_calls))
        for private in (sub, tenant, user, "private-region", "private-group", "private-env", "8.8.8.8"):
            self.assertNotIn(private, output.getvalue())

    def test_invalid_ip_blocks(self):
        for address in ("10.0.0.1", "224.0.0.1", "not-an-address"):
            with self.subTest(address=address), \
                 patch.dict(os.environ, {"PREFLIGHT_OPERATOR_IPV4": address}), \
                 patch.object(preflight, "cli_prefix", return_value=None), \
                 contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(preflight.main(["--subscription", "x", "--location", "y"]), 2)


if __name__ == "__main__":
    unittest.main()
