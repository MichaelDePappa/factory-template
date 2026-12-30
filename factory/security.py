"""Read-only repository and optional history checks. Never print matched values."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "factory"))
from policy import SECRET, hygiene, git, require


def workflows(tracked):
    files = sorted(p for p in tracked if re.fullmatch(r"\.github/workflows/[^/]+\.ya?ml", p))
    require(files, "missing GitHub Actions workflow")
    for name in files:
        path = Path(name)
        require(not path.is_symlink(), "unexpected linked workflow")
        text = path.read_text(encoding="utf-8")
        require(not re.search(r"(?m)^[^#\n]*\bpull_request_target\b", text),
                f"avoid privileged PR events in {name}")
        for action in re.findall(r"(?m)^\s*(?:-\s*)?uses:\s*['\x22]?([^\s#'\x22]+)", text):
            require(action.startswith("./") or re.fullmatch(r"[\w./-]+@[a-f0-9]{40}", action),
                    f"pin every external action to its full SHA in {name}")
        for block in re.split(r"(?m)^\s*-\s+(?=uses:|name:|run:)", text):
            if "uses: actions/checkout@" in block:
                require("persist-credentials: false" in block, f"disable stored checkout credentials in {name}")
    return len(files)


def history():
    require(git("rev-parse", "--is-shallow-repository").strip() == "false", "fetch complete history")
    # Search added text from all fetched refs, including the root commit.
    log = subprocess.Popen(["git", "log", "--all", "--root", "-m", "-p", "--no-ext-diff",
                            "--no-textconv", "--no-color", "--format=", "--unified=0"],
                           stdout=subprocess.PIPE)
    with log.stdout:
        # Account for the single diff marker before the beginning of added text.
        added = SECRET.replace("^-----", ".*-----").replace("(^|[^[:alnum:]_])", "(.*[^[:alnum:]_])?")
        matches = subprocess.run(["grep", "-E", r"^\+(" + added + ")"],
                                 stdin=log.stdout, stdout=subprocess.DEVNULL)
    require(log.wait() == 0 and matches.returncode in (0, 1), "history scan failed")
    require(matches.returncode == 1, "possible historic credential, review privately and rotate if exposed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--history", action="store_true")
    args = parser.parse_args()
    try:
        os.chdir(ROOT)
        count = workflows(hygiene())
        if args.history:
            history()
        print(f"Security checks passed for tracked files and {count} workflows" +
              (" including fetched text history" if args.history else ""))
    except (OSError, ValueError) as exc:
        sys.exit(f"security: {exc}")
