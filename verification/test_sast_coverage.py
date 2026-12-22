import unittest

from check_sast_coverage import evaluate, expected_sources, explicit_sources


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.files = {
            "services/api/app/main.py",
            "services/mcp/server.py",
            "apps/web/src/main.tsx",
            "apps/mobile/App.tsx",
            "scripts/preflight.py",
            "verification/check_sast_coverage.py",
        }

    def test_requires_all_scopes_and_scanned_sources(self):
        self.assertEqual(expected_sources(self.files), self.files)
        with self.assertRaises(ValueError):
            expected_sources(self.files - {"apps/mobile/App.tsx"})
        with self.assertRaises(ValueError):
            evaluate({"results": [], "errors": [], "paths": {"scanned": []}}, self.files)

    def test_module_scripts_are_required_and_explicit_paths_are_validated(self):
        script = "apps/mobile/scripts/apply-compat.mjs"
        self.assertIn(script, expected_sources(self.files | {script}))
        installed = "apps/mobile/node_modules/metro/src/Assets.js"
        self.assertEqual(explicit_sources([installed]), {installed})
        for invalid in ([], [""], ["/absolute.js"], ["../outside.js"], ["windows\\path.js"]):
            with self.assertRaises(ValueError):
                explicit_sources(invalid)
        report = {"results": [], "errors": [], "paths": {"scanned": ["./" + installed]}}
        self.assertEqual(evaluate(report, {installed}), (1, 0))
        with self.assertRaises(ValueError):
            evaluate(report, {installed, "apps/mobile/node_modules/simple-plist/dist/parse.js"})

    def test_findings_and_scanner_errors_block(self):
        report = {"results": [], "errors": [], "paths": {"scanned": list(self.files)}}
        self.assertEqual(evaluate(report, self.files), (len(self.files), 0))
        for field in ("results", "errors"):
            bad = dict(report, **{field: [{}]})
            with self.assertRaises(ValueError):
                evaluate(bad, self.files)
        low = {"extra": {"metadata": {"security-severity": "medium"}}}
        high = {"extra": {"metadata": {"security-severity": "high"}}}
        self.assertEqual(evaluate(dict(report, results=[low]), self.files), (len(self.files), 1))
        with self.assertRaises(ValueError):
            evaluate(dict(report, results=[high]), self.files)


if __name__ == "__main__":
    unittest.main()
