"""Fail closed unless SAST covered each tracked application source file."""
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys

SCOPES = (
    "services/api/app/", "services/mcp/", "apps/web/src/", "apps/mobile/",
    "scripts/", "verification/",
)
EXTENSIONS = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}


def explicit_sources(paths):
    sources = set()
    for path in paths:
        posix = PurePosixPath(path)
        if not path or "\\" in path or ":" in path or posix.is_absolute() or ".." in posix.parts:
            raise ValueError(f"Invalid required source path: {path!r}")
        sources.add(path)
    if not sources:
        raise ValueError("No required source paths were supplied")
    return sources


def expected_sources(paths):
    sources = {
        path for path in paths
        if path.startswith(SCOPES)
        and Path(path).suffix in EXTENSIONS
        and not ({"test", "tests", "__tests__"} & set(Path(path).parts))
        and not Path(path).name.startswith("test_")
        and not Path(path).name.endswith((".test.ts", ".test.tsx", ".test.js"))
    }
    if any(not any(path.startswith(scope) for path in sources) for scope in SCOPES):
        raise ValueError("A required application source scope is empty")
    return sources


def evaluate(report, expected):
    if not isinstance(report, dict) or not isinstance(report.get("results"), list):
        raise ValueError("Invalid SAST report")
    if not isinstance(report.get("errors"), list) or report["errors"]:
        raise ValueError("SAST reported errors or missing error evidence")
    paths = report.get("paths")
    if not isinstance(paths, dict) or not isinstance(paths.get("scanned"), list):
        raise ValueError("Missing SAST coverage evidence")
    scanned = {path.removeprefix("./") for path in paths["scanned"] if isinstance(path, str)}
    missing = expected - scanned
    if missing:
        raise ValueError("SAST did not scan: " + ", ".join(sorted(missing)))
    lower = 0
    for finding in report["results"]:
        try:
            severity = finding["extra"]["metadata"]["security-severity"]
            if isinstance(severity, bool):
                raise ValueError()
            if isinstance(severity, str) and severity.lower() in {"low", "medium", "high", "critical"}:
                blocking = severity.lower() in {"high", "critical"}
            else:
                score = float(severity)
                if not 0 <= score <= 10:
                    raise ValueError()
                blocking = score >= 7
        except (KeyError, TypeError, ValueError):
            raise ValueError("SAST finding has unknown security severity") from None
        if blocking:
            raise ValueError("SAST found a high or critical issue")
        lower += 1
    return len(expected), lower


def main():
    if len(sys.argv) < 2:
        raise SystemExit("Usage: check_sast_coverage.py REPORT [REQUIRED_PATH ...]")
    try:
        if len(sys.argv) > 2:
            expected = explicit_sources(sys.argv[2:])
            missing = sorted(path for path in expected if not Path(path).is_file())
            if missing:
                raise ValueError("Required source is missing: " + ", ".join(missing))
            label = "required installed"
        else:
            result = subprocess.run(
                ["git", "ls-files", "-z", "--", *SCOPES],
                check=True, stdout=subprocess.PIPE,
            )
            expected = expected_sources(result.stdout.decode("utf-8").split("\0"))
            label = "tracked application"
        report = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
        count, lower = evaluate(report, expected)
        print(f"SAST covered {count} {label} source files; {lower} lower-severity finding(s) need review.")
    except (OSError, UnicodeError, ValueError, subprocess.SubprocessError) as error:
        raise SystemExit(f"SAST evidence failed: {error}") from None


if __name__ == "__main__":
    main()
