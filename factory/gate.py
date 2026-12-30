"""Verify a factory checkout. Application mode is the default, including in CI."""

import json
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlsplit


CHECKS = ("typecheck", "lint", "test", "live")
REQUIRED_SKILLS = {
    "code-review", "create-skill", "design-principles",
    "empirical-research", "perf-analysis", "project-goals",
    "ai-cost-management", "database-design", "deployment", "incident-response",
    "observability", "product-design", "security-review", "testing-strategy",
}
TEMPLATE_REPO = "MichaelDePappa/factory-template"
PLACEHOLDER = re.compile(r"(?<![a-z])(?:TODOs?|TBD|FIXME|CHANGEME)(?![a-z])", re.I)
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


class GateError(ValueError):
    """An actionable failure that can be printed without exposing hook output."""


def require(condition, message):
    if not condition:
        raise GateError(message)


def regular(path):
    require(not path.is_symlink() and path.is_file(), f"expected a regular file at {path}")
    return path


def checkout_env():
    # Don't let an inherited checkout or index select a different candidate.
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


def git(root, *args):
    result = subprocess.run(["git", *args], cwd=root, env=checkout_env(), capture_output=True)
    require(result.returncode == 0, "cannot verify Git checkout and HEAD")
    return result.stdout.rstrip(b"\n")


def candidate(root, ci):
    require(not git(root, "rev-parse", "--show-prefix"), "expected a Git repository root")
    sha = git(root, "rev-parse", "--verify", "HEAD^{commit}").decode("ascii")
    require(re.fullmatch(r"[a-f0-9]{40}(?:[a-f0-9]{24})?", sha), "invalid commit SHA")
    if "GITHUB_ACTIONS" in os.environ or "GITHUB_SHA" in os.environ:
        require(os.environ.get("GITHUB_SHA") == sha, "GITHUB_SHA must match HEAD")
    if ci:
        dirty = git(root, "status", "--porcelain", "--untracked-files=all", "--ignore-submodules=none")
        require(not dirty, "CI requires a clean checkout with no tracked changes or untracked files")
    return sha


def frontmatter(text, name):
    # Deliberately narrow YAML subset. Both fields are single-line strings.
    header, end, body = text.removeprefix("---\n").partition("\n---\n")
    error = f"invalid SKILL.md frontmatter or body in {name}"
    require(text.startswith("---\n") and end and body.strip(), error)
    fields = {}
    for line in header.splitlines():
        key, sep, value = line.partition(": ")
        require(sep and key in {"name", "description"} and key not in fields, error)
        value = value.strip()
        require(value, error)
        if value.startswith('"'):
            try:
                value = json.loads(value)
            except ValueError:
                raise GateError(error) from None
        elif value.startswith("'"):
            require(re.fullmatch(r"'(?:[^']|'')*'", value), error)
            value = value[1:-1].replace("''", "'")
        else:
            require(value[0] not in "-?:,[]{}#&*!|>%@\x60" and not re.search(r":(\s|$)|\s#", value), error)
            require(value.lower() not in {"null", "true", "false", "yes", "no", "on", "off"}, error)
        require(value.isprintable() and any(c.isalpha() for c in value), error)
        fields[key] = value
    require(fields.get("name") == name and 0 < len(fields.get("description", "")) <= 1024, error)


# Inline Markdown links and reference definitions, including angle-bracket paths.
LINK = re.compile(r"(?:\]\(\s*|^ {0,3}\[[^\]\n]+\]:\s*)(?:<([^>\n]+)>|((?:[^\s()]+|\([^()\n]*\))+))", re.M)


def local_links(root, path, text):
    links = set()
    for bracketed, target in LINK.findall(text):
        url = urlsplit(bracketed or target)
        if url.scheme in {"http", "https", "mailto"}:
            continue
        error = f"broken or nonlocal file link in {path.relative_to(root)}"
        require(not url.scheme and not url.netloc, error)
        dest = (path.parent / unquote(url.path)).resolve() if url.path else path
        require(dest.is_relative_to(root) and dest.exists(), error)
        if url.fragment and dest.suffix.lower() == ".md":
            anchors = set()
            for title in re.findall(r"^#{1,6}[ \t]+(.+)$", dest.read_text(encoding="utf-8"), re.M):
                slug = re.sub(r"[^\w -]", "", title.strip().lower()).replace(" ", "-")
                name, count = slug, 0
                while name in anchors:
                    count += 1
                    name = f"{slug}-{count}"
                anchors.add(name)
            require(unquote(url.fragment) in anchors, f"broken heading in {path.relative_to(root)}")
        links.add(dest)
    return links


def validate_skills(root: Path, *, template: bool = False) -> None:
    root = root.resolve()
    require(regular(root / "CLAUDE.md").read_bytes() == b"@AGENTS.md\n", "CLAUDE.md must point to @AGENTS.md")
    index = regular(root / "AGENTS.md")
    text = index.read_text(encoding="utf-8")
    indexed = local_links(root, index, text)
    skills = root / ".agents/skills"
    require(skills.is_dir() and not skills.is_symlink() and not skills.parent.is_symlink(), "missing skills directory")
    names = {p.name for p in skills.iterdir() if p.is_dir()}
    require(REQUIRED_SKILLS <= names, "missing required skills: " + ", ".join(sorted(REQUIRED_SKILLS - names)))
    for name in sorted(names):
        folder = skills / name
        require(SLUG.fullmatch(name) and len(name) <= 64 and not folder.is_symlink(), "invalid skill directory")
        path = regular(folder / "SKILL.md")
        source = path.read_text(encoding="utf-8")
        frontmatter(source, name)
        require(path in indexed, f"link {name}/SKILL.md from AGENTS.md")
        local_links(root, path, source)
    if not template:
        require(not PLACEHOLDER.search(text), "placeholder in AGENTS.md")
        for path in skills.rglob("*"):
            require(not path.is_symlink(), "symlink in skills directory")
            if path.is_file():
                data = path.read_bytes().decode("utf-8", errors="replace")
                require(not PLACEHOLDER.search(data), f"placeholder in {path.relative_to(root)}")


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("duplicate JSON field")
    return fields


def read_json(path, label):
    require(regular(path).stat().st_size <= 65536, f"oversized {label}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    except (ValueError, RecursionError):
        raise GateError(f"invalid or duplicate JSON in {label}") from None
    require(isinstance(data, dict), f"expected JSON object in {label}")
    return data


def validate_command(kind, command):
    error = f"{kind} requires a direct command array with no shell, inline eval or no-op"
    require(isinstance(command, list) and command, error)
    for arg in command:
        require(isinstance(arg, str) and arg.strip() and arg.isprintable(), error)
        require(not re.search(r"[|;&\x60]|\$\(", arg), error)
    program = Path(command[0]).name.lower().removesuffix(".exe")
    require(program not in {
        "sh", "bash", "dash", "zsh", "ksh", "fish", "cmd", "powershell", "pwsh",
        "env", "eval", "exec", "true", "false", "exit", ":", "echo", "printf", "noop",
    }, error)
    for arg in command[1:]:
        require(arg not in {"-c", "-e", "--eval", "--if-present"} and not arg.startswith("--eval="), error)
        if program.startswith(("python", "pypy")):
            require(not re.match(r"-[bBdEhiIOPqRsSuvVx]*c", arg), error)
        if program in {"node", "nodejs", "bun", "deno"}:
            require(not arg.startswith(("-e", "-p", "--print")) and arg != "eval", error)


def validate_project(root: Path) -> dict:
    project = read_json(root / "factory/project.json", "factory/project.json")
    require(set(project) == {"name", "profiles", "checks"}, "expected only name, profiles and checks")
    name, profiles, checks = project["name"], project["profiles"], project["checks"]
    require(isinstance(name, str) and name.strip() and name.isprintable(), "invalid project name")
    require(isinstance(profiles, list) and profiles and
            all(isinstance(p, str) and SLUG.fullmatch(p) for p in profiles) and
            len(set(profiles)) == len(profiles), "expected a nonempty list of distinct profiles")
    require(isinstance(checks, dict) and set(checks) == set(CHECKS), "expected typecheck, lint, test and live checks")
    for kind in CHECKS:
        validate_command(kind, checks[kind])
    require(not PLACEHOLDER.search(json.dumps(project)), "placeholder in factory/project.json")
    return checks


def run_check(root, kind, command, sha):
    print(f"verify: running {kind}", flush=True)
    run_id = secrets.token_hex(16)
    with tempfile.TemporaryDirectory(prefix="factory-") as folder:
        report = Path(folder).resolve() / "result.json"
        env = dict(os.environ, FACTORY_REPORT=str(report), FACTORY_SHA=sha,
                   FACTORY_RUN_ID=run_id, FACTORY_CHECK=kind)
        # Logs can contain credentials. Only emit our own result and failure reason.
        result = subprocess.run(command, cwd=root, env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=900)
        require(result.returncode == 0, f"{kind} exited with status {result.returncode}")
        require(report.exists(), f"{kind} did not write FACTORY_REPORT")
        info = report.lstat()
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"invalid {kind} report file")
        data = read_json(report, f"{kind} report")
        expected = {"check": kind, "sha": sha, "run_id": run_id}
        counts = {"passed", "failed", "skipped"}
        require(set(data) == expected.keys() | counts, f"unexpected fields in {kind} report")
        require(all(data[k] == v for k, v in expected.items()), f"stale or mismatched {kind} report")
        require(all(type(data[k]) is int for k in counts) and data["passed"] > 0 and
                data["failed"] == data["skipped"] == 0, f"{kind} requires positive passes, zero failed and zero skipped")
        print(f"verify: {kind} passed {data['passed']}", flush=True)


def main(args):
    require(sys.version_info >= (3, 11), "Python 3.11 or later is required")
    require(args in ([], ["--template"]), "usage: scripts/verify.sh [--template]")
    template = bool(args)
    root = Path(__file__).resolve().parents[1]
    ci = bool(os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS") or os.environ.get("GITHUB_SHA"))
    require("FACTORY_INITIALIZED" not in os.environ, "remove FACTORY_INITIALIZED override")
    if template and ci:
        require(os.environ.get("GITHUB_REPOSITORY") == TEMPLATE_REPO, "template CI is restricted to the template repository")
    state = regular(root / ".factory-state").read_bytes()
    expected = "FACTORY_INITIALIZED=" + ("0" if template else "1")
    require(state == (expected + "\n").encode(), f".factory-state must contain exactly {expected} and a newline")
    sha = candidate(root, ci)
    if ci:
        required = [".factory-state", "AGENTS.md", "CLAUDE.md", "scripts/verify.sh", "factory/gate.py"]
        required.extend(str(p.relative_to(root)) for p in root.glob(".agents/skills/*/SKILL.md"))
        if not template:
            required.extend(["factory/policy.py", "factory/project.json"])
        git(root, "ls-files", "--error-unmatch", "--", *required)
    print(f"verify: {'template' if template else 'application'} at {sha}", flush=True)
    validate_skills(root, template=template)
    if not template:
        checks = validate_project(root)
        if ci:
            profiles = read_json(root / "factory/project.json", "project")["profiles"]
            inputs = [f"factory/profiles/{p}.json" for p in profiles]
            for args in checks.values():
                for index, arg in enumerate(args):
                    entry = root / arg
                    if entry.is_file():
                        if index == 0 and Path(arg).is_absolute() and not entry.resolve().is_relative_to(root):
                            continue  # System runtime such as /usr/bin/python3
                        require(not entry.is_symlink() and entry.resolve().is_relative_to(root),
                                "expected a local adapter")
                        inputs.append(str(entry.resolve().relative_to(root)))
            git(root, "--literal-pathspecs", "ls-files", "--error-unmatch", "--", *inputs)
        policy = regular(root / "factory/policy.py")
        result = subprocess.run([sys.executable, "-I", str(policy)], cwd=root, env=checkout_env())
        require(result.returncode == 0, "project policy failed")
        for kind in CHECKS:
            run_check(root, kind, checks[kind], sha)
            require(candidate(root, ci) == sha, "HEAD changed during verification")
    print("verify: template integrity only" if template else "verify: ok")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except subprocess.TimeoutExpired:
        sys.exit("verify: check exceeded 900 seconds")
    except (OSError, ValueError, RuntimeError) as error:
        sys.exit(f"verify: {error}")
