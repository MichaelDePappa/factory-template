"""Exercise the real policy CLI against disposable Git repositories."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


FACTORY = Path(__file__).resolve().parents[1]
BASE = {"security", "deployment", "monitoring", "recovery"}
EXPECTED = {
    "web": {"ux", "accessibility", "data", "uploads", "performance"},
    "ai": {"model-safety", "data", "cost"},
    "finance": {"money", "audit", "data"},
    "enterprise": {"isolation", "audit", "data"},
    "commerce": {"checkout", "money", "data"},
    "internal": {"access", "audit", "data"},
    "automation": {"replay", "cost", "data"},
    "library": {"compatibility", "packaging"},
    "cli": {"cli-contract", "compatibility"},
}


class PolicyTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(HOME=tmp.name, GIT_CONFIG_NOSYSTEM="1")
        self.git("init", "-q")
        shutil.copytree(FACTORY / "profiles", self.repo / "factory/profiles")
        shutil.copy(FACTORY / "policy.py", self.repo / "factory")
        self.project = self.repo / "factory/project.json"
        self.configure(["cli"])

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo, env=self.env, text=True).strip()

    def policy(self, *args, error=None):
        result = subprocess.run([sys.executable, "-I", "factory/policy.py", *args],
                                cwd=self.repo, env=self.env, capture_output=True, text=True)
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0 if error is None else 1, output)
        self.assertNotIn("Traceback", output)
        if error:
            self.assertIn(error, output)
        return output

    def configure(self, profiles):
        checks = {key: ["make", key] for key in ("test", "typecheck", "lint", "live")}
        self.project.write_text(json.dumps({"name": "demo", "checks": checks, "profiles": profiles}))

    def test_profiles_have_release_criteria_but_pr_needs_no_reports(self):
        self.assertEqual({p.stem for p in (FACTORY / "profiles").glob("*.json")}, EXPECTED.keys())
        for profile, extra in EXPECTED.items():
            with self.subTest(profile=profile):
                self.configure([profile])
                lines = self.policy("--requirements").splitlines()[1:]
                self.assertEqual({line.split(":")[0] for line in lines}, BASE | extra)
        self.configure(list(EXPECTED))
        self.assertIn("baseline checks passed", self.policy())
        criteria = self.policy("--requirements")
        self.assertIn("data: [ai]", criteria)
        self.assertIn("data: [enterprise]", criteria)

    def test_invalid_selection_and_files_fail_closed(self):
        for bad in (None, "web", [], ["unknown"], ["web", "web"], [{}], ["../web"]):
            with self.subTest(profiles=bad):
                self.configure(bad)
                self.policy(error="select distinct profiles")
        self.configure(["web"])
        definition = self.repo / "factory/profiles/web.json"
        definition.write_text('{"id":"web","when":"browser","release":{}}')
        self.policy(error="invalid profile")
        definition.unlink()
        self.policy(error="regular file")
        self.project.write_text('{"profiles":["cli"],"profiles":[]}')
        self.policy(error="duplicate JSON field")

    def test_env_and_secret_checks_target_tracked_files_only(self):
        (self.repo / "src").mkdir()
        js = self.repo / "src/app.js"
        js.write_text("const secret = process.env.SECRET;\nconst apiKey = 'fake-for-testing';\n")
        (self.repo / ".env.example").write_text("SECRET=\n")
        (self.repo / "key.pem").write_text("-----BEGIN PUBLIC KEY-----\nexample\n-----END PUBLIC KEY-----\n")
        self.git("add", ".")
        envfile = self.repo / "src/.env.production"
        envfile.write_text("EXAMPLE=1\n")
        self.policy()
        self.git("add", "src/.env.production")
        self.policy(error="untrack local environment")
        self.git("rm", "-q", "-f", "src/.env.production")
        secret = "ghp_" + "a" * 36
        js.write_text(f"const key = '{secret}';\n")
        self.assertNotIn(secret, self.policy(error="src/app.js"))
        self.git("add", "src/app.js")
        js.write_text("const key = process.env.KEY;\n")
        self.assertNotIn(secret, self.policy(error="possible credential"))
        self.git("add", "src/app.js")
        (self.repo / "key.pem").write_text("-----BEGIN OPENSSH PRIVATE KEY-----\nfixture\n")
        self.policy(error="key.pem")

    def make_reports(self, profiles=("cli",)):
        self.configure(profiles)
        self.git("add", ".")
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "-qm", "fixture")
        self.sha = self.git("rev-parse", "HEAD")
        self.directory = self.repo / "build"
        self.directory.mkdir()
        self.manifest = self.directory / "evidence.json"
        keys = BASE.union(*(EXPECTED[p] for p in profiles))
        files = {key: f"{key}.xml" for key in keys}
        self.evidence = {"commit": self.sha, "reports": files}
        self.manifest.write_text(json.dumps(self.evidence))
        for key, file in files.items():
            (self.directory / file).write_text(
                f'<testsuites><testsuite name="factory.{key}.{self.sha}" tests="1">'
                f'<testcase classname="cli" name="test_{key}"/></testsuite></testsuites>')

    def check_release(self, error=None):
        self.policy("--release", self.manifest, error=error)

    def test_candidate_and_complete_coverage_required(self):
        self.make_reports()
        self.check_release()
        self.evidence["commit"] = "0" * 40
        self.manifest.write_text(json.dumps(self.evidence))
        self.check_release("regenerate")
        self.evidence["commit"] = self.sha
        self.evidence["reports"].pop("security")
        self.manifest.write_text(json.dumps(self.evidence))
        self.check_release("cover exactly")
        self.configure(["web"])
        self.check_release("clean candidate")

    def test_each_control_needs_distinct_scoped_passing_cases(self):
        self.make_reports()
        security = self.directory / "security.xml"
        valid = security.read_text()
        for invalid, message in [
            (valid.replace(self.sha, "stale"), "suite named"),
            (valid.replace("security", "monitoring"), "suite named"),
            (valid.replace("test_security", "test_monitoring"), "reuses a test"),
            (valid.replace('tests="1"', 'tests="2"'), "inconsistent"),
            (valid.replace('name="test_security"', 'status="failed" name="fail"'), "unsuccessful"),
            (valid.replace('/>', ' result="failed"/>'), "unsuccessful"),
            (valid.replace('/>', ' status="run" result="skipped"/>'), "unsuccessful"),
            (valid.replace('</testsuite>', '<testsuites><testsuite failures="1"/></testsuites></testsuite>'),
             "unsuccessful"),
            (valid.replace("/>", "><failure/></testcase>"), "unsuccessful"),
            (valid.replace("/>", "><skipped/></testcase>"), "unsuccessful"),
            (valid.replace('<testcase classname="cli" name="test_security"/>', ""), "individual"),
            (f"<!DOCTYPE testsuites>{valid}", "remove DTDs"),
        ]:
            with self.subTest(message=message):
                security.write_text(invalid)
                self.check_release(message)

    def test_shared_controls_need_coverage_for_each_profile(self):
        self.make_reports(["ai", "web"])
        self.check_release("at least 2 individual")
        data = self.directory / "data.xml"
        data.write_text(data.read_text().replace('tests="1"', 'tests="2"').replace(
            "</testsuite>", '<testcase name="other_data_test"/></testsuite>'))
        self.check_release()

    def test_production_rejects_copied_release_reports_and_other_deployments(self):
        self.make_reports()
        self.check_release()
        post = self.repo / "post"
        shutil.copytree(self.directory, post)
        manifest = post / "evidence.json"
        production = ("--production", manifest)
        self.policy(*production, error="requires a valid --deployment-id")
        self.policy("--release", self.manifest, "--deployment-id", "run-12", error="requires --production")
        self.policy(*production, "--deployment-id", "bad.id", error="requires a valid --deployment-id")
        self.policy(*production, "--deployment-id", "run-12", error="suite named")
        for report in post.glob("*.xml"):
            report.write_text(report.read_text().replace('name="factory.', 'name="factory.production.run-12.'))
        self.policy(*production, "--deployment-id", "run-12")
        self.policy(*production, "--deployment-id", "run-13", error="suite named")
        self.policy("--release", manifest, error="suite named")

    def test_reports_are_confined_to_evidence_directory(self):
        self.make_reports()
        path = self.directory / "security.xml"
        outside = self.repo / "outside.xml"
        path.replace(outside)
        path.symlink_to(outside)
        self.check_release("inside the evidence directory")
        self.evidence["reports"]["security"] = "../outside.xml"
        self.manifest.write_text(json.dumps(self.evidence))
        self.check_release("inside the evidence directory")
