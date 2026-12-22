import unittest

from check_sast_coverage import evaluate, expected_sources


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
