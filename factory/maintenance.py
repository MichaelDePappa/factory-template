"""Check the reviewed local inventory and optionally find newer upstream releases."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "factory"))
from setup_tools import checked, digest, inventory, require
UPSTREAM = "https://github.com/MichaelDePappa/factory-template.git"


def semver(name):
    if not re.fullmatch(r"v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", name):
        return None
    return tuple(map(int, name[1:].split(".")))


def latest(lines):
    tags = []
    for row in lines.splitlines():
        sha, sep, ref = row.partition("\trefs/tags/")
        key = semver(ref)
        if sep and key and re.fullmatch("[0-9a-f]{40}", sha):
            tags.append((key, ref, sha))
    require(tags, "no stable upstream release found")
    return max(tags)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true", help="read public release tags")
    args = parser.parse_args()
    lock = inventory(ROOT)
    local = "v" + lock["version"]
    for key, expected in lock["files"].items():
        path = checked(ROOT, key)
        require(path.is_file(), f"managed file absent: {key}")
        if digest(path) != expected:
            print("Local customization:", key)
    print("Installed", local)
    if args.online:
        result = subprocess.run(["git", "ls-remote", "--tags", "--refs", UPSTREAM, "refs/tags/v*"],
                                check=True, text=True, capture_output=True, timeout=40,
                                env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
        number, tag, object_id = latest(result.stdout)
        print("Latest stable release", tag, object_id)
        if number > semver(local):
            print("::warning::New factory release available. Inspect the tag and dry-run scripts/upgrade.")
            if os.environ.get("GITHUB_OUTPUT"):
                with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
                    print("tag=" + tag, file=out)
                    print("object=" + object_id, file=out)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"maintenance: {exc}")
