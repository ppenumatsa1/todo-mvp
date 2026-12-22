import unittest

from check_dependency_coverage import REQUIRED, dependency_files


class DependencyCoverageTests(unittest.TestCase):
    def test_requires_all_resolved_locks(self):
        with self.assertRaises(ValueError):
            dependency_files(REQUIRED - {"services/api/requirements-pinned.txt"})

    def test_includes_additional_requirements_files(self):
        files = dependency_files(REQUIRED | {"services/api/requirements.txt"})
        self.assertIn("services/api/requirements.txt", files)

    def test_rejects_unscanned_lock_and_unlocked_npm_manifest(self):
        with self.assertRaises(ValueError):
            dependency_files(REQUIRED | {"services/api/requirements.lock"})
        with self.assertRaises(ValueError):
            dependency_files(REQUIRED | {"apps/new/package.json"})


if __name__ == "__main__":
    unittest.main()
