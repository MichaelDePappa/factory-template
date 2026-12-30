"""Black-box regression tests against disposable, committed Git checkouts."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
CHECKS = ("typecheck", "lint", "test", "live")
SKILLS = ("design-principles", "project-goals", "perf-analysis", "code-review",
          "empirical-research", "create-skill", "ai-cost-management", "database-design",
          "deployment", "incident-response", "observability", "product-design",
          "security-review", "testing-strategy", "extra")
ADAPTER = r'''
import json, os, pathlib, sys
kind = os.environ["FACTORY_CHECK"]
assert kind == sys.argv[1]
path = pathlib.Path(os.environ["FACTORY_REPORT"])
assert not path.exists()
data = dict(check=kind, run_id=os.environ["FACTORY_RUN_ID"], sha=os.environ["FACTORY_SHA"],
            passed=10, failed=0, skipped=0)
with open("trace", "a") as trace:
    print(json.dumps(dict(data, path=str(path))), file=trace)
print("sensitive stdout: 15 passed, verify-tests: 1, verify-work: 1")
print("sensitive stderr", file=sys.stderr)
bad = os.environ.get("BAD") if kind == os.environ.get("TARGET", "typecheck") else None
if bad == "missing":
    sys.exit(0)
if bad == "modify":
    pathlib.Path("AGENTS.md").write_text("updated")
if bad == "untracked":
    pathlib.Path("generated.py").write_text("value = 1")
if bad == "partial":
    del data["failed"]
if bad and bad.startswith("{"):
    data.update(json.loads(bad))
body = json.dumps(data)
if bad == "malformed":
    body = "99 passed"
if bad == "duplicate":
    body = '{"skipped":1,' + body[1:]
if bad == "symlink":
    other = path.with_name("other")
    other.write_text(body)
    path.symlink_to(other)
else:
    path.write_text(body)
if bad == "nonzero":
    sys.exit(7)
'''


class GateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        for name in ("scripts/verify.sh", "factory/gate.py"):
            (self.root / name).parent.mkdir()
            shutil.copy(ROOT / name, self.root / name)
        self.write(".factory-state", "FACTORY_INITIALIZED=1\n")
        self.write("CLAUDE.md", "@AGENTS.md\n")
        self.write("factory/policy.py", "import sys\nassert sys.flags.isolated\n")
        self.write("adapter.py", ADAPTER)
        self.write(".gitignore", "/trace\n")
        self.write("factory/profiles/web.json", "{}")
        self.index = "".join(f"[{s}](.agents/skills/{s}/SKILL.md)\n" for s in SKILLS)
        self.write("AGENTS.md", self.index)
        for name in SKILLS:
            self.write(f".agents/skills/{name}/SKILL.md",
                       f"---\nname: {name}\ndescription: Check {name}.\n---\n# Purpose\n")
        self.project = dict(name="demo", profiles=["web"],
                            checks={k: ["python3", "-I", "adapter.py", k] for k in CHECKS})
        self.write("factory/project.json", json.dumps(self.project))
        self.git("init", "-q")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.commit()

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, text=True,
                                       env={"PATH": os.environ["PATH"]}).strip()

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-qm", "fixture")
        self.sha = self.git("rev-parse", "HEAD")

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode())

    def verify(self, *args, fail=None, **env):
        result = subprocess.run([str(self.root / "scripts/verify.sh"), *args], cwd=self.root.parent,
                                env={"PATH": os.environ["PATH"], **env},
                                text=True, capture_output=True, timeout=15)
        output = result.stdout + result.stderr
        self.assertNotIn("sensitive", output)
        self.assertNotIn("Traceback", output)
        if fail is None:
            self.assertEqual(result.returncode, 0, output)
        else:
            self.assertNotEqual(result.returncode, 0, output)
            self.assertIn(fail, output)
        return output

    def test_fresh_reports_for_each_hook_and_run(self):
        for _ in range(2):
            self.assertIn("verify: ok", self.verify(FACTORY_SHA="stale", FACTORY_RUN_ID="old",
                                                   FACTORY_CHECK="wrong", FACTORY_REPORT="unused"))
        rows = [json.loads(s) for s in (self.root / "trace").read_text().splitlines()]
        self.assertEqual([r["check"] for r in rows], list(CHECKS) * 2)
        self.assertEqual({r["sha"] for r in rows}, {self.sha})
        self.assertEqual(len({r["run_id"] for r in rows}), 8)
        self.assertEqual(len({r["path"] for r in rows}), 8)
        self.assertTrue(all(not Path(r["path"]).exists() for r in rows))

    def test_state_must_be_literal_and_cannot_be_overridden(self):
        self.verify("--template", fail=".factory-state")
        self.verify("--tem", fail="usage")
        for override in ("", "0", "1", "unexpected"):
            self.verify(FACTORY_INITIALIZED=override, fail="override")
        one = "FACTORY_INITIALIZED=1"
        for invalid in ("", "1\n", one, one + " \n", one + "\r\n", one + "\n" + one + "\n",
                        one + "\nother\n", "FACTORY_INITIALIZED=0\n", "FACTORY_INITIALIZED=yes\n"):
            with self.subTest(invalid=invalid):
                self.write(".factory-state", invalid)
                self.verify(fail=".factory-state")
        (self.root / ".factory-state").unlink()
        self.verify(fail=".factory-state")
        self.verify("--template", fail=".factory-state")

    def test_template_is_explicit_and_restricted_in_ci(self):
        self.write(".factory-state", "FACTORY_INITIALIZED=0\n")
        self.write("factory/project.json", "{}")
        self.write("AGENTS.md", self.index + "TODO\n")
        self.commit()
        self.verify(fail=".factory-state")
        self.assertIn("template integrity only", self.verify("--template"))
        self.verify("--template", CI="1", fail="restricted")
        self.verify("--template", GITHUB_ACTIONS="true", GITHUB_SHA=self.sha,
                    GITHUB_REPOSITORY="someone/app", fail="restricted")
        self.verify("--template", GITHUB_ACTIONS="true", GITHUB_SHA=self.sha,
                    GITHUB_REPOSITORY="MichaelDePappa/factory-template")
        self.assertFalse((self.root / "trace").exists())

    def test_head_mismatch_missing_head_or_dirty_ci(self):
        self.verify(GITHUB_ACTIONS="true", fail="GITHUB_SHA")
        self.verify(GITHUB_ACTIONS="true", GITHUB_SHA="a" * 40, fail="GITHUB_SHA")
        self.verify(GITHUB_ACTIONS="true", GITHUB_SHA=self.sha)
        self.verify(CI="1", BAD="modify", fail="clean checkout")
        self.verify(CI="1", fail="clean checkout")
        self.git("add", "AGENTS.md")
        self.verify(CI="1", fail="clean checkout")
        shutil.rmtree(self.root / ".git")
        self.verify(fail="Git checkout")

    def test_untracked_output_stops_ci_before_the_next_check(self):
        output = self.verify(CI="1", BAD="untracked", fail="untracked")
        self.assertIn("typecheck passed", output)
        self.assertNotIn("running lint", output)

    def test_untracked_state_cannot_activate_a_ci_checkout(self):
        self.write(".git/info/exclude", "/.factory-state\n")
        self.git("rm", "--cached", "-q", ".factory-state")
        self.git("commit", "-qm", "untrack state")
        self.verify(CI="1", fail="Git checkout")

    def test_skills_must_exist_and_be_indexed(self):
        self.write("AGENTS.md", self.index.split("[extra]")[0] + ".agents/skills/extra/SKILL.md")
        self.verify(fail="link extra")
        self.write("AGENTS.md", self.index.split("[extra]")[0])
        (self.root / ".agents/skills/extra/SKILL.md").unlink()
        self.verify(fail="regular file")
        shutil.rmtree(self.root / ".agents/skills/create-skill")
        self.write("AGENTS.md", "empty\n")
        self.verify(fail="missing required skills")

    def test_untracked_ci_inputs_are_rejected(self):
        for filename in ("adapter.py", "factory/profiles/web.json", ".agents/skills/extra/SKILL.md"):
            with self.subTest(filename=filename):
                self.write(".git/info/exclude", f"/{filename}\n")
                self.git("rm", "--cached", "-q", filename)
                self.git("commit", "-qm", "untrack required input")
                self.verify(CI="1", fail="Git checkout")
                self.write(".git/info/exclude", "")
                self.commit()

    def test_absolute_path_cannot_bypass_tracked_inputs(self):
        self.write(".git/info/exclude", "/adapter.py\n")
        self.git("rm", "--cached", "-q", "adapter.py")
        for kind in CHECKS:
            self.project["checks"][kind][2] = str(self.root / "adapter.py")
        self.write("factory/project.json", json.dumps(self.project))
        self.git("add", "factory/project.json")
        self.git("commit", "-qm", "untracked absolute adapter")
        self.verify(CI="1", fail="Git checkout")

    def test_frontmatter_is_checked_inside_delimiters(self):
        for invalid in ("---\ntitle: junk\n---\nname: extra\ndescription: outside\n",
                        "---\nname: extra\ndescription: Valid\n", "no frontmatter",
                        "---\nname: wrong\ndescription: Good\n---\nBody\n",
                        "---\nname: extra\nname: extra\ndescription: Good\n---\nBody\n",
                        *(f"---\nname: extra\ndescription: {v}\n---\nBody\n"
                          for v in (" ", '""', "'  '", "# comment", "{}", "null", "false", "[x]"))):
            with self.subTest(invalid=invalid):
                self.write(".agents/skills/extra/SKILL.md", invalid)
                self.verify(fail="frontmatter")

    def test_pointer_links_and_placeholders(self):
        self.write("CLAUDE.md", "@AGENTS.md\nduplicated instructions")
        self.verify(fail="CLAUDE.md")
        self.write("CLAUDE.md", "@AGENTS.md\n")
        self.write("AGENTS.md", self.index + "[ok](.agents/skills/extra/SKILL.md#purpose)")
        self.verify()
        self.write("AGENTS.md", self.index + "[missing](.agents/skills/extra/SKILL.md#gone)")
        self.verify(fail="broken heading")
        for suffix in ("[page](missing.md#heading)", "[page](../)", "[doc]: missing.md"):
            self.write("AGENTS.md", self.index + suffix)
            self.verify(fail="file link")
        self.write("AGENTS.md", self.index + "TODOs\n")
        self.verify(fail="placeholder")
        self.write("AGENTS.md", self.index)
        self.write(".agents/skills/extra/notes.md", "__todo_name__\n")
        self.verify(fail="placeholder")
        path = self.root / ".agents/skills/extra/SKILL.md"
        self.write(path, path.read_text() + "[bad](<missing file.md>)")
        self.verify(fail="file link")

    def test_no_policy_failure_is_ignored(self):
        self.write("factory/policy.py", "raise SystemExit(1)")
        self.verify(fail="policy failed")
        self.assertFalse((self.root / "trace").exists())

    def test_configuration_and_commands(self):
        for override in (dict(name=False), dict(profiles=[]), dict(profiles=["web", "web"]),
                         dict(checks={}), dict(other=True), dict(name="TODO")):
            self.write("factory/project.json", json.dumps(dict(self.project, **override)))
            self.verify(fail="verify:")
        self.write("factory/project.json", '{"name":"old",' + json.dumps(self.project)[1:])
        self.verify(fail="duplicate JSON")
        for bad in ("python3 adapter.py", [], ["  "], [1], ["true"], ["/bin/sh", "-c", "exit 0"],
                    ["python3", "-c", "pass"], ["node", "--eval", "1"], ["npm", "run", "--if-present"],
                    ["python3", "-Icpass"], ["node", "-e1"],
                    ["python3", "adapter.py", "|", "tee", "log"]):
            with self.subTest(bad=bad):
                self.project["checks"]["live"] = bad
                self.write("factory/project.json", json.dumps(self.project))
                self.verify(fail="live requires a direct command")
        self.assertFalse((self.root / "trace").exists())

    def test_failed_missing_or_forged_report(self):
        for mode, failure in (("nonzero", "status 7"), ("missing", "did not write"),
                              ("malformed", "invalid"), ("partial", "unexpected fields"),
                              ("duplicate", "duplicate JSON"), ("symlink", "invalid"),
                              ('{"extra":1}', "unexpected fields"), ('{"sha":"old"}', "mismatched"),
                              ('{"run_id":"old"}', "mismatched"), ('{"check":"live"}', "mismatched")):
            with self.subTest(mode=mode):
                self.verify(BAD=mode, fail=failure)

    def test_counts_are_exact_integers_and_every_hook_requires_work(self):
        for kind in CHECKS:
            with self.subTest(kind=kind):
                self.verify(BAD='{"passed":0}', TARGET=kind, fail=f"{kind} requires positive")
        for key, values in (("passed", [-1, True, 1.0, "1", None]),
                            ("failed", [-1, 1, False]), ("skipped", [-1, 1, 0.0])):
            for value in values:
                with self.subTest(key=key, value=value):
                    self.verify(BAD=json.dumps({key: value}), fail="requires positive")


if __name__ == "__main__":
    unittest.main()
