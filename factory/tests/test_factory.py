"""End-to-end tests of the public getting-started instructions."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "factory"))
from maintenance import latest, semver


class PublicCheckout(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = {"PATH": os.environ["PATH"], "HOME": tmp.name}
        for f in subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0"):
            if f:
                file = self.root / f
                file.parent.mkdir(exist_ok=True, parents=True)
                shutil.copy2(ROOT / f, file)
        self.call("git", "init", "-q")
        self.commit()

    def call(self, *args, success=True, env=None):
        proc = subprocess.run(args, cwd=self.root, env=env or self.env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True, timeout=60)
        self.assertEqual(proc.returncode == 0, success, proc.stdout)
        return proc.stdout.strip()

    def commit(self):
        self.call("git", "add", ".")
        self.call("git", "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                  "commit", "-qm", "test fixture")

    def test_fresh_checkout_to_working_consumer(self):
        self.assertIn(".factory-state", self.call("scripts/verify.sh", success=False))
        ci = dict(self.env, GITHUB_ACTIONS="true", GITHUB_REPOSITORY="example/consumer",
                  GITHUB_SHA=self.call("git", "rev-parse", "HEAD"))
        self.call("scripts/verify.sh", "--template", env=ci, success=False)
        self.call("python3", "-I", "factory/ci.py", env=ci, success=False)
        self.call("scripts/bootstrap", "--example")
        self.call("scripts/bootstrap", "--activate")
        self.call("scripts/doctor")
        self.commit()
        ci["GITHUB_SHA"] = self.call("git", "rev-parse", "HEAD")
        out = self.call("python3", "-I", "factory/ci.py", env=ci)
        self.assertIn("verify: live passed", out)
        self.assertIn("level 3", self.call("scripts/readiness"))
        self.call("scripts/readiness", "--release", "absent.json", success=False)
        path = self.root / "factory/examples/temperature/temperature.py"
        path.write_text("raise RuntimeError('regression')\n")
        self.commit()
        self.call("scripts/verify.sh", success=False)

    def test_untracked_import_blocks_ci_and_readiness_but_not_local_checks(self):
        self.call("scripts/bootstrap", "--example", "--activate")
        adapter = self.root / "factory/examples/temperature/check.py"
        adapter.write_text(adapter.read_text() + "\nimport demo_helper\n")
        self.commit()
        adapter.with_name("demo_helper.py").write_text("value = 1\n")
        self.call("git", "config", "status.showUntrackedFiles", "no")
        self.assertIn("verify: ok", self.call("scripts/verify.sh"))
        ci = self.call("scripts/verify.sh", env=dict(self.env, CI="1"), success=False)
        self.assertIn("untracked", ci)
        self.assertNotIn("running typecheck", ci)
        self.assertIn("level 0", self.call("scripts/readiness", success=False))
        self.commit()
        self.assertIn("level 3", self.call("scripts/readiness"))

    def test_credential_removed_from_tip_still_blocks_history(self):
        file = self.root / "example.txt"
        file.write_text("code = gh" + "p_" + "A" * 36)
        self.commit()
        file.unlink()
        self.commit()
        self.call("python3", "-I", "factory/security.py")
        output = self.call("python3", "-I", "factory/security.py", "--history", success=False)
        self.assertIn("historic", output)
        self.assertNotIn("A" * 36, output)

    def test_privileged_inline_workflow_fails(self):
        workflow = self.root / ".github/workflows/unsafe.yml"
        workflow.write_text("on: [pull_request_target]\njobs: {}\n")
        self.commit()
        self.assertIn("privileged", self.call("python3", "-I", "factory/security.py", success=False))

    def test_merge_only_history_is_scanned(self):
        self.call("git", "config", "user.name", "Fixture")
        self.call("git", "config", "user.email", "test@example.invalid")
        self.call("git", "switch", "-c", "topic")
        (self.root / "topic").write_text("ordinary change")
        self.commit()
        self.call("git", "switch", "-")
        self.call("git", "merge", "--no-ff", "--no-commit", "topic")
        file = self.root / "transient.txt"
        file.write_text("gh" + "p_" + "A" * 36)
        self.commit()
        file.unlink()
        self.commit()
        self.assertIn("historic", self.call("python3", "-I", "factory/security.py", "--history", success=False))

    def test_version_comparison(self):
        sha = "a" * 40
        rows = [sha + "\trefs/tags/" + t for t in ["v2.2.0", "v2.11.3", "v3.0.0-rc1", "v3.0.0^{}"]]
        self.assertEqual(latest("\n".join(rows)), ((2, 11, 3), "v2.11.3", sha))
        self.assertIsNone(semver("v2.0.0; untrusted"))
        with self.assertRaises(ValueError):
            latest("")
