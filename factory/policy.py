"""Check the project's profile selection, Git hygiene and optional release evidence."""

import argparse
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

PROJECT = Path("factory/project.json")
PROFILES = Path("factory/profiles")
IDS = {"web", "ai", "finance", "enterprise", "commerce", "internal", "automation", "library", "cli"}
BASE = {
    "security": "Exercise a denied operation and a malformed input. Check logs and error output for sensitive data.",
    "deployment": "Install or deploy the candidate in an isolated target. Verify the actual artifact starts and completes a smoke test.",
    "monitoring": "Induce a controlled failure and observe the expected user-safe diagnostic, metric or alert.",
    "recovery": "Rehearse rollback or restoration after a failed update. Check the prior version and data are usable.",
}

# POSIX ERE for git grep. Report filenames only. Generic variable names, public
# key blocks and credential IDs are deliberately outside this narrow check.
SECRET = (
    r"^-----BEGIN ((RSA|EC|DSA|OPENSSH|ENCRYPTED) )?PRIVATE KEY-----[[:space:]]*$"
    r"|(^|[^[:alnum:]_])(gh[pousr]_[[:alnum:]]{36}|github_pat_[[:alnum:]_]{82}"
    r"|[sr]k_live_[[:alnum:]]{24,}|sk-(proj|svcacct)-[[:alnum:]_-]{40,})([^[:alnum:]_-]|$)"
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_fields(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON field")
    return result


def read_json(path, fields):
    require(path.is_file() and not path.is_symlink(), f"expected a regular file at {path}")
    try:
        obj = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    except ValueError as error:
        raise ValueError(f"invalid JSON in {path}: {error}") from error
    require(isinstance(obj, dict) and obj.keys() == set(fields),
            f"{path} must contain exactly {', '.join(fields)}")
    return obj


def nonempty(value):
    return isinstance(value, str) and bool(value.strip()) and "\0" not in value


def requirements():
    project = read_json(PROJECT, ("name", "profiles", "checks"))
    require(nonempty(project["name"]), "project name must be a nonempty string")
    checks = project["checks"]
    require(isinstance(checks, dict) and checks.keys() == {"typecheck", "lint", "test", "live"}
            and all(isinstance(cmd, list) and cmd and all(map(nonempty, cmd))
                    for cmd in checks.values()),
            "set typecheck, lint, test and live to nonempty argument arrays")
    selected = project["profiles"]
    require(isinstance(selected, list) and selected and all(map(nonempty, selected))
            and set(selected) <= IDS and len(selected) == len(set(selected)),
            f"select distinct profiles from {', '.join(sorted(IDS))}")

    controls = {name: [text] for name, text in BASE.items()}
    for profile in selected:
        path = PROFILES / f"{profile}.json"
        rule = read_json(path, ("id", "when", "release"))
        release = rule["release"]
        require(rule["id"] == profile and nonempty(rule["when"])
                and isinstance(release, dict) and release
                and all(re.fullmatch("[a-z][a-z0-9-]*", key) and nonempty(text)
                        for key, text in release.items()), f"invalid profile definition in {path}")
        for key, text in release.items():
            controls.setdefault(key, []).append(f"[{profile}] {text}")
    return selected, controls


def git(*args, allow_empty=False):
    result = subprocess.run(["git", *args], capture_output=True)
    if result.returncode != 0 and not (allow_empty and result.returncode == 1):
        raise ValueError(f"git {args[0]} failed. Run policy from a complete Git checkout.")
    return os.fsdecode(result.stdout)


def hygiene():
    require(not git("rev-parse", "--show-prefix").strip(), "run from the repository root")
    require(not git("ls-files", "-u"), "resolve unmerged paths in the Git index")
    tracked = set(git("ls-files", "-z").split("\0"))
    bad_env = []
    for path in tracked:
        name = Path(path).name.lower()
        if (name == ".env" or name.startswith(".env.")) and not name.endswith(
                (".example", ".sample", ".template")):
            bad_env.append(path)
    require(not bad_env, f"untrack local environment files {sorted(bad_env)!r} and commit a sanitized .env.example")

    matches = set()
    for scope in [("--cached",), ()]:
        files = git("grep", "-z", "-I", "-l", "-E", *scope, "-e", SECRET, "--", allow_empty=True)
        matches.update(filter(None, files.split("\0")))
    require(not matches, f"possible credential in {sorted(matches)!r}. Remove it and rotate any exposed secret.")
    return tracked


def verify_report(path, control, commit, seen, minimum, deployment_id):
    """Require one named suite with real testcase records, never a summary alone."""
    label = f"{control} report"
    prefix = "factory" if deployment_id is None else f"factory.production.{deployment_id}"
    expected = f"{prefix}.{control}.{commit}"
    require(path.is_file() and path.stat().st_size <= 16 * 1024 * 1024,
            f"{label} must be a regular JUnit file of at most 16 MiB")
    xml = path.read_text(encoding="utf-8")
    require("<!DOCTYPE" not in xml and "<!ENTITY" not in xml, f"remove DTDs from {label}")
    root = ET.fromstring(xml)
    suite = root
    if root.tag == "testsuites":
        require(len(root) == 1, f"{label} must have a single test suite")
        suite = root[0]
    require(suite.tag == "testsuite" and suite.get("name") == expected,
            f"{label} requires a suite named {expected}")
    cases = suite.findall("testcase")
    require(len(cases) >= minimum and not suite.findall("testsuite"),
            f"{label} must include at least {minimum} individual test case(s) in one suite")
    for node in (root, suite):
        require(node.get("tests", str(len(cases))) == str(len(cases))
                and all(node.get(attr, "0") == "0" for attr in ("errors", "failures", "skipped", "disabled")),
                f"{label} has failing, skipped or inconsistent totals")
    allowed = {"testsuites": {"testsuite"}, "testsuite": {"testcase", "properties", "system-out", "system-err"},
               "testcase": {"properties", "system-out", "system-err"}, "properties": {"property"}}
    for node in root.iter():
        require(all(child.tag in allowed.get(node.tag, ()) for child in node),
                f"{label} contains an unsuccessful test or unsupported JUnit structure")
        if node.tag in {"testsuites", "testsuite", "testcase"}:
            require(node.get("result", "passed").lower() in {"pass", "passed", "success", "completed"}
                    and node.get("status", "passed").lower() in {"pass", "passed", "run", "success"},
                    f"{label} contains an unsuccessful test or suite")
    for case in cases:
        name = (case.get("classname", "").strip(), case.get("name", "").strip())
        require(name[1], f"{label} contains an unnamed test")
        require(name not in seen, f"{label} reuses a test. Exercise each control separately.")
        seen.add(name)


def release(manifest, selected, controls, tracked, deployment_id=None):
    commit = git("rev-parse", "--verify", "HEAD").strip()
    required = {str(PROJECT), *(str(PROFILES / f"{p}.json") for p in selected)}
    require(required <= tracked and not git("status", "--porcelain", "--untracked-files=no"),
            "commit the project and selected profiles and run release checks on a clean candidate")
    evidence = read_json(manifest, ("commit", "reports"))
    require(evidence["commit"] == commit, f"regenerate release evidence for HEAD {commit}")
    reports = evidence["reports"]
    require(isinstance(reports, dict) and reports.keys() == controls.keys(),
            f"reports must cover exactly {', '.join(sorted(controls))}. Run --requirements for details.")
    directory = manifest.resolve().parent
    seen = set()
    for control, filename in reports.items():
        require(nonempty(filename) and not Path(filename).is_absolute(),
                f"{control} requires a relative JUnit file path")
        path = (directory / filename).resolve()
        require(directory in path.parents, f"{control} report must stay inside the evidence directory")
        verify_report(path, control, commit, seen, len(controls[control]), deployment_id)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--requirements", action="store_true", help="show release criteria for selected profiles")
    mode.add_argument("--release", type=Path, metavar="EVIDENCE.json", help="also validate candidate JUnit evidence")
    mode.add_argument("--production", type=Path, metavar="EVIDENCE.json", help="validate post-deploy evidence")
    parser.add_argument("--deployment-id", help="expected ID from the trusted deployment system")
    args = parser.parse_args()
    if args.production:
        require(args.deployment_id and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}", args.deployment_id),
                "--production requires a valid --deployment-id")
    else:
        require(args.deployment_id is None, "--deployment-id requires --production")
    selected, controls = requirements()
    print("policy: profiles " + ", ".join(selected))
    if args.requirements:
        for name, criteria in sorted(controls.items()):
            for text in criteria:
                print(f"{name}: {text}")
        return
    tracked = hygiene()
    print("policy: baseline checks passed")
    if args.release or args.production:
        release(args.release or args.production, selected, controls, tracked, args.deployment_id)
        stage = "production" if args.production else "release"
        print(f"policy: accepted reports for {len(controls)} {stage} controls")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RecursionError, RuntimeError, ET.ParseError) as error:
        sys.exit(f"policy: {error}")
