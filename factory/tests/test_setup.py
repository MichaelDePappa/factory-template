"""Exercise the public offline setup commands in disposable checkouts."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "factory"))
from gate import REQUIRED_SKILLS
from setup_tools import ACTIVE, CORE, EXAMPLE, LOCK, PROJECT, STARTER, STATE, VERSION


class SetupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="factory setup ")
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.source = self.work / "source"
        self.app = self.work / "app"
        self.app.mkdir()
        for key in CORE:
            (self.source / key).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / key, self.source / key)
        links = []
        for name in sorted(REQUIRED_SKILLS):
            key = f".agents/skills/{name}/SKILL.md"
            links.append(f"[{name}]({key})")
            path = self.source / key
            path.parent.mkdir(parents=True, exist_ok=True)
            body = "TODO" if name in ("design-principles", "project-goals") else "Guide"
            path.write_text(f"---\nname: {name}\ndescription: Test guide\n---\n{body}\n")
        (self.source / "AGENTS.md").write_text("\n".join(links))
        (self.source / "CLAUDE.md").write_text("@AGENTS.md\n")
        (self.source / "README.md").write_text("Factory\n")
        (self.source / ".github/workflows").mkdir(parents=True)
        (self.source / ".github/workflows/ci.yml").write_text("name: template\n")
        (self.source / STATE).write_bytes(STARTER)
        self.release("2.0.0")

    def command(self, root, *args, fails=False):
        result = subprocess.run([root / "scripts" / args[0], *args[1:]], cwd=self.work,
                                text=True, capture_output=True, timeout=15)
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode != 0, fails, output)
        self.assertNotIn("Traceback", output)
        return output

    def release(self, version):
        (self.source / VERSION).write_text(version + "\n")
        self.command(self.source, "bootstrap", "--inventory-only")

    def install(self, *args, fails=False):
        return self.command(self.source, "bootstrap", "--target", self.app, *args, fails=fails)

    def upgrade(self, *args, fails=False):
        return self.command(self.app, "upgrade", "--source", self.source, *args, fails=fails)

    def test_existing_repo_idempotent_and_explicit(self):
        keep = ("AGENTS.md", "CLAUDE.md", "README.md", ".github/workflows/ci.yml", "docs/setup.md")
        for key in keep:
            (self.app / key).parent.mkdir(parents=True, exist_ok=True)
            (self.app / key).write_text("app owned")
        self.command(self.source, "audit", self.app, fails=True)
        self.assertFalse((self.app / LOCK).exists())
        args = ("--name", "calendar", "--profile", "web", "--profile", "ai")
        self.install(*args)
        project = self.app / PROJECT
        data = json.loads(project.read_text())
        self.assertEqual(data["profiles"], ["web", "ai"])
        self.assertEqual(data["name"], "calendar")
        self.assertEqual(data["checks"], dict.fromkeys(("typecheck", "lint", "test", "live"), []))
        data["checks"]["lint"] = ["python3", "lint.py"]
        project.write_text(json.dumps(data))
        self.install(*args)
        self.assertEqual(json.loads(project.read_text()), data)
        self.install("--name", "new-name", fails=True)
        self.install("--activate", fails=True)
        self.assertEqual((self.app / STATE).read_bytes(), STARTER)
        for key in keep:
            self.assertEqual((self.app / key).read_text(), "app owned")

    def test_example_activation_and_reports(self):
        self.install("--example")
        self.assertEqual((self.app / STATE).read_bytes(), STARTER)
        self.command(self.app, "bootstrap", "--example")
        self.command(self.app, "bootstrap", "--activate")
        self.assertEqual((self.app / STATE).read_bytes(), ACTIVE)
        self.command(self.app, "bootstrap", "--activate")
        self.command(self.app, "bootstrap", "--inventory-only", fails=True)
        checks = json.loads((self.app / PROJECT).read_text())["checks"]
        for kind, command in checks.items():
            report = self.work / f"{kind}.json"
            env = dict(os.environ, FACTORY_SHA="candidate", FACTORY_CHECK=kind,
                       FACTORY_RUN_ID="test-run", FACTORY_REPORT=str(report))
            subprocess.run(command, env=env, cwd=self.app, timeout=15, check=True, capture_output=True)
            result = json.loads(report.read_text())
            self.assertGreater(result.pop("passed"), 0)
            self.assertEqual(result, dict(sha="candidate", check=kind, run_id="test-run",
                                          failed=0, skipped=0))
        (self.app / EXAMPLE / "test_temperature.py").unlink()
        report = self.work / "empty.json"
        env.update(FACTORY_CHECK="test", FACTORY_REPORT=str(report))
        run = subprocess.run(checks["test"], env=env, cwd=self.app, timeout=15, capture_output=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertFalse(report.exists())

    def test_example_refuses_modified_guides(self):
        path = self.source / ".agents/skills/project-goals/SKILL.md"
        path.write_text("Project-specific goals\n")
        self.command(self.source, "bootstrap", "--example", fails=True)
        self.assertEqual(path.read_text(), "Project-specific goals\n")
        self.assertFalse((self.source / PROJECT).exists())

    def test_preview_upgrade_and_keep_app_changes(self):
        self.install("--example", "--activate")
        template = self.source / "factory/ci.py"
        template.write_text("# upstream revision\n")
        guide = ".agents/skills/project-goals/SKILL.md"
        (self.source / guide).write_text("New template\n")
        (self.source / ".github/workflows/ci.yml").write_text("name: new\n")
        unchanged = [PROJECT, STATE, guide, ".github/workflows/ci.yml"]
        baseline = {key: (self.app / key).read_bytes() for key in unchanged}
        self.release("2.1.0")
        self.assertIn("dry run", self.upgrade())
        self.assertEqual((self.app / VERSION).read_text(), "2.0.0\n")
        self.assertNotEqual((self.app / "factory/ci.py").read_bytes(), template.read_bytes())
        self.upgrade("--apply")
        self.assertEqual((self.app / "factory/ci.py").read_bytes(), template.read_bytes())
        self.assertEqual((self.app / VERSION).read_text(), "2.1.0\n")
        self.assertEqual(baseline, {key: (self.app / key).read_bytes() for key in unchanged})
        self.assertIn("Already up to date", self.upgrade("--apply"))
        self.release("2.0.9")
        self.assertIn("downgrade", self.upgrade("--apply", fails=True))

    def test_conflicts_stop_the_entire_plan(self):
        self.install("--example")
        (self.app / "factory/security.py").write_text("# local\n")
        (self.source / "factory/security.py").write_text("# upstream\n")
        other = self.app / "factory/ci.py"
        original = other.read_bytes()
        (self.source / "factory/ci.py").write_text("# upstream\n")
        self.release("2.1.0")
        self.assertIn("conflict", self.upgrade("--apply", fails=True))
        self.assertEqual(other.read_bytes(), original)
        self.assertEqual((self.app / VERSION).read_text(), "2.0.0\n")
        self.assertEqual((self.app / "factory/security.py").read_text(), "# local\n")

    def test_rejects_untrusted_paths_and_bad_digests(self):
        self.install("--example")
        self.release("2.1.0")
        lock = self.source / LOCK
        clean = lock.read_bytes()
        for key in ("../escape", "/tmp/outside", "scripts/../README.md", ".github/workflows/ci.yml"):
            bad = json.loads(clean)
            bad["files"][key] = "0" * 64
            lock.write_text(json.dumps(bad))
            self.assertIn("unsafe inventory", self.upgrade("--apply", fails=True))
        lock.write_bytes(clean)
        path = self.source / "factory/ci.py"
        path.write_text("tampered\n")
        self.assertIn("digest mismatch", self.upgrade("--apply", fails=True))
        path.unlink()
        path.symlink_to(self.app / "factory/ci.py")
        self.assertIn("symlink", self.upgrade("--apply", fails=True))
        path.unlink()
        shutil.copy2(self.app / "factory/ci.py", path)
        target = self.app / "docs"
        target.rename(self.work / "outside")
        target.symlink_to(self.work / "outside", target_is_directory=True)
        self.assertIn("symlink", self.upgrade("--apply", fails=True))
        self.assertEqual((self.app / VERSION).read_text(), "2.0.0\n")


if __name__ == "__main__":
    unittest.main()
