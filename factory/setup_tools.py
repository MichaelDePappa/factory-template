"""Local, offline setup and versioned upgrades for factory projects."""

import argparse
from contextlib import chdir
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "factory"))
from gate import CHECKS, git, read_json, require, validate_project, validate_skills
from policy import IDS, requirements

PROJECT = "factory/project.json"
LOCK = ".factory-lock.json"
VERSION = ".factory-version"
STATE = ".factory-state"
STARTER = b"FACTORY_INITIALIZED=0\n"
ACTIVE = b"FACTORY_INITIALIZED=1\n"
EXAMPLE = "factory/examples/temperature"
PROFILES = sorted(IDS)
GUIDES = ("design-principles", "project-goals")
SEEDS = ("AGENTS.md", "CLAUDE.md", "README.md", ".github/workflows/ci.yml")
# Restrict even a malformed or hostile inventory to known framework paths.
CORE = {
    "factory/LICENSE",
    "scripts/bootstrap", "scripts/doctor", "scripts/upgrade", "scripts/audit",
    "scripts/verify.sh", "scripts/readiness", "factory/gate.py", "factory/setup_tools.py",
    "factory/ci.py", "factory/maintenance.py", "factory/security.py", "factory/policy.py",
    "docs/setup.md", "docs/profiles.md",
    *(f"factory/profiles/{profile}.json" for profile in PROFILES),
    *(f"{EXAMPLE}/{name}" for name in (
        "temperature.py", "test_temperature.py", "check.py", "design-principles.md", "project-goals.md"
    )),
}
EXTRA = re.compile(r"(?:factory/tests/test_[a-z0-9_]+\.py|\.agents/skills/[a-z0-9-]+/SKILL\.md)")


def checked(root, key):
    """Reject links in every component before any file read or replacement."""
    require(not root.is_symlink() and root.is_dir(), f"expected a directory at {root}")
    require(re.fullmatch(r"[.a-zA-Z0-9_/-]+", key), "invalid file path")
    path = root
    for segment in key.split("/"):
        require(segment not in ("", ".", ".."), f"unsafe path {key}")
        require(not path.exists() or path.is_dir(), f"expected a directory at {path}")
        path = path / segment
        require(not path.is_symlink(), f"refusing symlink at {path}")
    require(not path.exists() or path.is_file(), f"expected regular file at {path}")
    return path


def write(path, data, executable=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        tmp = Path(out.name)
        try:
            out.write(data)
            out.close()
            tmp.chmod(0o755 if executable else 0o644)
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)


def encode(data):
    return (json.dumps(data, indent=2) + "\n").encode()


def version(root):
    raw = checked(root, VERSION).read_bytes()
    require(re.fullmatch(rb"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\n", raw),
            "expected MAJOR.MINOR.PATCH and newline in .factory-version")
    return raw.decode().strip()


def digest(path):
    # Preserve executable-bit changes as well as edits.
    mode = b"x" if path.stat().st_mode & 0o111 else b"-"
    return hashlib.sha256(mode + path.read_bytes()).hexdigest()


def inventory(root):
    lock = read_json(checked(root, LOCK), LOCK)
    require(set(lock) == {"version", "files"} and lock["version"] == version(root),
            "inventory version differs from .factory-version")
    files = lock["files"]
    require(isinstance(files, dict) and CORE <= files.keys(), "incomplete inventory")
    for key, value in files.items():
        require(key in CORE or EXTRA.fullmatch(key), f"unsafe inventory entry {key}")
        require(isinstance(value, str) and re.fullmatch("[a-f0-9]{64}", value), f"bad digest for {key}")
    return lock


def release_inventory():
    require(checked(ROOT, STATE).read_bytes() == STARTER and not checked(ROOT, PROJECT).exists(),
            "inventory generation is only for an unconfigured template release")
    keys = CORE.copy()
    for pattern in ("factory/tests/test_*.py", ".agents/skills/*/SKILL.md"):
        for path in ROOT.glob(pattern):
            key = path.relative_to(ROOT).as_posix()
            require(EXTRA.fullmatch(key), f"invalid framework path {key}")
            keys.add(key)
    files = {key: digest(checked(ROOT, key)) for key in sorted(keys)}
    write(checked(ROOT, LOCK), encode({"version": version(ROOT), "files": files}))
    print(f"Recorded {len(files)} files in {LOCK}")


def transfer(source, target, *, install=False, apply=False):
    """Plan every update before writing. Ignore source files outside the inventory."""
    incoming = inventory(source)
    existing = None if install else inventory(target)
    if existing:
        def number(lock):
            return tuple(map(int, lock["version"].split(".")))
        require(number(incoming) >= number(existing), "refusing a downgrade")
        require(number(incoming) != number(existing) or incoming == existing,
                "different contents under the same version")
        require(existing["files"].keys() <= incoming["files"].keys(),
                "removed framework files require a manual migration")
    pending, conflicts = {}, []
    for key, new in incoming["files"].items():
        src, dest = checked(source, key), checked(target, key)
        require(digest(src) == new, f"source digest mismatch for {key}")
        old = existing["files"].get(key) if existing else None
        local = digest(dest) if dest.exists() else None
        if local == new:
            continue
        if local == old:
            pending[key] = src
        elif old == new or key.startswith((".agents/", "docs/")):
            print(f"Keep local {key}")
        else:
            conflicts.append(key)
    if install:
        for key in SEEDS:
            if not checked(target, key).exists():
                pending[key] = checked(source, key)
                require(pending[key].is_file(), f"missing seed {key}")
        if not checked(target, STATE).exists():
            pending[STATE] = checked(source, STATE)
            require(pending[STATE].read_bytes() == STARTER, "expected unconfigured template source")
    if existing != incoming:
        pending[VERSION] = checked(source, VERSION)
        pending[LOCK] = checked(source, LOCK)
    print(f"Factory {incoming['version']} ({'apply' if apply else 'dry run'})")
    for key in pending:
        print(f"Update {key}")
    require(not conflicts, "local conflicts, no files written: " + ", ".join(conflicts))
    if apply:
        for key, path in pending.items():
            write(checked(target, key), path.read_bytes(), bool(path.stat().st_mode & 0o111))
    if not pending:
        print("Already up to date")


def configuration(args, path):
    if args.example:
        require(not args.name and not args.profile, "--example supplies its own name and profile")
        return {"name": "temperature", "profiles": ["cli"], "checks": {
            kind: ["python3", "-I", "-B", f"{EXAMPLE}/check.py", kind] for kind in CHECKS
        }}
    if path.exists():
        project = read_json(path, PROJECT)
        require((not args.name or project.get("name") == args.name)
                and (not args.profile or project.get("profiles") == args.profile),
                f"existing settings differ, edit {PROJECT} directly")
        return project
    require(args.name and args.name.strip() and args.name.isprintable(), "provide --name APP")
    require(args.profile and len(set(args.profile)) == len(args.profile), "provide distinct --profile IDs")
    return {"name": args.name, "profiles": args.profile, "checks": {key: [] for key in CHECKS}}


def example_changes(root, source, lock):
    changes = {}
    for guide in GUIDES:
        key = f".agents/skills/{guide}/SKILL.md"
        example = f"{EXAMPLE}/{guide}.md"
        dest, src = checked(root, key), checked(source, example)
        require(digest(src) == lock["files"].get(example), f"modified example {guide}")
        if dest.exists() and dest.read_bytes() == src.read_bytes():
            continue
        require((not dest.exists() and root != source) or digest(dest) == lock["files"].get(key),
                f"refusing to replace customized {guide}")
        changes[dest] = src.read_bytes()
    return changes


def wiring(root):
    project = checked(root, PROJECT)
    checks = validate_project(root)
    for profile in read_json(project, PROJECT)["profiles"]:
        checked(root, f"factory/profiles/{profile}.json")
    with chdir(root):
        requirements()
    for kind, command in checks.items():
        program = command[0]
        available = (os.access(root / program, os.X_OK) and (root / program).is_file()
                     if "/" in program else shutil.which(program))
        require(available, f"{kind} executable missing: {program}")


def bootstrap(args):
    if args.inventory_only:
        require(not any((args.example, args.activate, args.name, args.profile, args.target)),
                "use --inventory-only by itself")
        return release_inventory()
    root = args.target.absolute() if args.target else ROOT
    project = checked(root, PROJECT)
    config = configuration(args, project)
    require(not project.exists() or read_json(project, PROJECT) == config, f"refusing to overwrite {PROJECT}")
    state = checked(root, STATE)
    if state.exists():
        require(state.read_bytes() in (STARTER, ACTIVE), "invalid .factory-state")
        require(state.read_bytes() == STARTER or project.exists(), "active state without a project")
    fresh = root != ROOT and not checked(root, LOCK).exists()
    source = ROOT if fresh else root
    lock = inventory(source)
    changes = example_changes(root, source, lock) if args.example else {}
    if fresh:
        require(not checked(root, VERSION).exists(), "target already versioned but missing inventory")
        transfer(ROOT, root, install=True, apply=True)
    require(state.exists(), "missing .factory-state")
    for path, content in changes.items():
        write(path, content)
    if not project.exists():
        write(project, encode(config))
        print(f"Created {PROJECT}")
    if args.activate:
        wiring(root)
        validate_skills(root)
        if state.read_bytes() != ACTIVE:
            write(state, ACTIVE)
        print("Activated. Run scripts/doctor and scripts/verify.sh from the project root.")
    elif state.read_bytes() == STARTER:
        print(f"Inactive. Review {PROJECT}, AGENTS.md and skills, then run scripts/bootstrap --activate.")
    else:
        print("Already active. Run scripts/verify.sh.")


def diagnose(root, audit):
    """Inspect data only. Never run a target repository's checks or scripts."""
    problems = []
    if audit:
        markers = ("package.json", "pyproject.toml", "go.mod", "Cargo.toml", "pom.xml", "Gemfile")
        print("Build manifests:", ", ".join(k for k in markers if (root / k).is_file()) or "none recognized")
        workflows = root / ".github/workflows"
        if (root / ".github").is_symlink() or workflows.is_symlink():
            print("Review linked workflow directory manually.")
        else:
            names = sorted(p.name for p in workflows.glob("*.y*ml") if p.is_file())
            print("GitHub workflows:", ", ".join(names) or "none found")
        print("Review your CI, repeated regressions, recent reverts and release requirements.")

    def check(label, action):
        try:
            action()
            print(f"OK    {label}")
        except (ValueError, OSError, RuntimeError) as error:
            problems.append(label)
            print(f"FIX   {label}: {error}")

    def files():
        lock = inventory(root)
        for key, expected in lock["files"].items():
            if digest(checked(root, key)) != expected:
                print(f"Local edit: {key}")

    def checkout():
        require(shutil.which("git") and (root / ".git").exists(), "install Git and initialize the repository")
        if not audit:
            git(root, "rev-parse", "--verify", "HEAD^{commit}")

    check("Git checkout", checkout)
    check("versioned files", files)
    check("agent guidance", lambda: validate_skills(root))
    check("project checks", lambda: wiring(root))
    check("activation", lambda: require(checked(root, STATE).read_bytes() == ACTIVE,
                                        "run scripts/bootstrap --activate after configuration"))
    print("Review workflow integration." if audit else "Run scripts/verify.sh for actual check results.")
    return 1 if problems else 0


def main():
    parser = argparse.ArgumentParser(prog=f"scripts/{sys.argv[1]}")
    command = sys.argv[1]
    if command == "bootstrap":
        parser.add_argument("--target", type=Path, help="install into an existing local directory")
        parser.add_argument("--name")
        parser.add_argument("--profile", action="append", choices=PROFILES)
        parser.add_argument("--example", action="store_true", help="configure the example temperature CLI")
        parser.add_argument("--activate", action="store_true", help="explicitly enable application verification")
        parser.add_argument("--inventory-only", action="store_true", help="record trusted release digests")
        bootstrap(parser.parse_args(sys.argv[2:]))
    elif command == "upgrade":
        parser.add_argument("--source", type=Path, required=True, help="trusted local template release")
        mode = parser.add_mutually_exclusive_group()
        mode.add_argument("--dry-run", action="store_true", help="preview changes (default)")
        mode.add_argument("--apply", action="store_true", help="perform the planned upgrade")
        args = parser.parse_args(sys.argv[2:])
        transfer(args.source.absolute(), ROOT, apply=args.apply)
    elif command in ("doctor", "audit"):
        if command == "audit":
            parser.add_argument("path", type=Path, nargs="?", default=ROOT)
        args = parser.parse_args(sys.argv[2:])
        return diagnose(args.path.absolute() if command == "audit" else ROOT, command == "audit")
    else:
        parser.error("unknown command")


if __name__ == "__main__":
    try:
        require(sys.version_info >= (3, 11), "Python 3.11 or later is required")
        sys.exit(main())
    except (OSError, ValueError, RuntimeError) as error:
        sys.exit(f"{sys.argv[1]}: {error}")
