"""Evaluate OSV evidence for this repository's actual dependency files."""

import importlib.util
from pathlib import Path
import subprocess
import sys


REQUIRED = {
    "apps/mobile/package-lock.json",
    "apps/web/package-lock.json",
    "services/api/requirements-pinned.txt",
    "services/api/requirements-dev-pinned.txt",
    "services/mcp/requirements.txt",
    "services/mcp/requirements-dev.txt",
}


def dependency_files(tracked):
    tracked = set(tracked)
    files = {
        path
        for path in tracked
        if Path(path).name == "package-lock.json"
        or (
            Path(path).name.startswith("requirements")
            and Path(path).name.endswith(".txt")
        )
    }
    if not REQUIRED <= files:
        raise ValueError("A required dependency lockfile is missing")
    for path in tracked:
        name = Path(path).name
        if name == "package.json" and str(
            Path(path).parent / "package-lock.json"
        ).replace("\\", "/") not in files:
            raise ValueError(f"npm manifest lacks a lockfile: {path}")
        if name.startswith("requirements") and name.endswith(".lock"):
            raise ValueError(f"Unsupported requirements lockfile: {path}")
    return files


def main():
    if len(sys.argv) != 4:
        raise SystemExit("Usage: check_dependency_coverage.py GATE REPORT SCANNER_EXIT")
    try:
        tracked = subprocess.run(
            ["git", "ls-files", "-z"],
            check=True,
            stdout=subprocess.PIPE,
        ).stdout.decode("utf-8").split("\0")
        files = dependency_files(tracked)
        spec = importlib.util.spec_from_file_location("security_gate", sys.argv[1])
        if spec is None or spec.loader is None:
            raise ValueError("Cannot load the pinned security evaluator")
        gate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gate)
    except (OSError, UnicodeError, ValueError, subprocess.SubprocessError) as error:
        raise SystemExit(f"Dependency evidence failed: {error}") from None
    try:
        gate.osv_report(sys.argv[2], ".", int(sys.argv[3]), expected_files=files)
    except gate.EvidenceError as error:
        raise SystemExit(f"Dependency evidence failed: {error}") from None


if __name__ == "__main__":
    main()
