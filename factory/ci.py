"""Run the public template's own tests or verify a downstream application."""
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "factory"))
from gate import TEMPLATE_REPO, require
from setup_tools import checked, digest, inventory


def self_test():
    lock = inventory(ROOT)
    for path, expected in lock["files"].items():
        require(digest(checked(ROOT, path)) == expected, f"inventory mismatch for {path}")
    for pattern in ("factory/tests/test_*.py", ".agents/skills/*/SKILL.md"):
        for path in ROOT.glob(pattern):
            require(path.relative_to(ROOT).as_posix() in lock["files"], "file missing from inventory")
    suite = unittest.defaultTestLoader.discover(str(ROOT / "factory/tests"))
    # Owner tooling belongs to the trusted source, outside installed application files.
    suite.addTests(unittest.TestLoader().discover(str(ROOT / "tools/tests")))
    required = {"test_gate", "test_policy", "test_setup", "test_factory", "test_github"}
    modules = {s.__class__.__module__ for m in suite for c in m for s in c}
    require(required <= modules, "missing factory self-test suite")
    # Isolated test fixtures create their own Git histories, distinct from CI.
    for k in list(os.environ):
        if k.startswith(("GIT_", "GITHUB_", "FACTORY_")) or k == "CI":
            del os.environ[k]
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    require(result.testsRun > 0 and result.wasSuccessful() and not result.skipped and
            not result.expectedFailures and not result.unexpectedSuccesses, "incomplete tests")


def main():
    os.chdir(ROOT)
    in_actions = "GITHUB_ACTIONS" in os.environ
    upstream = os.environ.get("GITHUB_REPOSITORY") == TEMPLATE_REPO
    if in_actions:
        require(len(sys.argv) == 1 and os.environ.get("GITHUB_SHA"), "missing Actions candidate")
    else:
        require(sys.argv[1:] in ([], ["--self-test"]), "unknown argument")
        upstream = sys.argv[1:] == ["--self-test"]
    if upstream:
        subprocess.run(["scripts/verify.sh", "--template"], check=True)
        subprocess.run([sys.executable, "-I", "-B", "factory/security.py"], check=True)
        self_test()
        print("Template integrity and example verified. No app release certified.")
    else:
        subprocess.run(["scripts/verify.sh"], check=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        sys.exit(f"ci: {e}")
