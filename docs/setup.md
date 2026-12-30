# Set up and maintain a project

Use a Git checkout with at least one commit, a POSIX shell and Python 3.11 or later. The setup commands use the standard library and local files. Install your application's dependencies separately. Start on a branch so you can inspect the generated files before merging.

## Try a working example

In a disposable, fresh checkout of the template, run these commands from the root.

```sh
scripts/bootstrap --example
scripts/bootstrap --activate
scripts/doctor
scripts/verify.sh
python3 factory/examples/temperature/temperature.py 25
```

The last command prints `77.0 F`. The [adapter](../factory/examples/temperature/check.py) inspects a function signature and four runtime return values, lints Python source, discovers three unit tests and launches two real CLI processes. This small runtime type check covers the example's public contract. Use your project's type checker for wider coverage.

The example writes its own project configuration and replaces only the two unchanged starter guides. It refuses to overwrite a different project configuration or edited guides. Use a separate checkout for your real project so passing example checks cannot hide missing application coverage.

## Start a project

For a new GitHub repository, run `scripts/github create OWNER/REPO` in a separate trusted factory checkout with owner authorization. For other routes, review [GitHub protection](https://github.com/MichaelDePappa/factory-template/blob/main/docs/github.md) and [coding assistant shortcuts](https://github.com/MichaelDePappa/factory-template/blob/main/docs/shortcuts.md). The owner tool belongs to the upstream checkout and is outside the application upgrade inventory.

In a fresh repository created from this template, select one or more [profiles](profiles.md).

```sh
scripts/bootstrap --name calendar --profile web --profile ai
```

Bootstrap creates `factory/project.json` with four empty command arrays and leaves the project inactive. Running it again with the same settings preserves edits. Change the project name, profiles or commands directly in that file. Commit it alongside `.factory-state`, `.factory-version`, `.factory-lock.json` and the project guidance.

1. Replace the starter guidance in `.agents/skills/design-principles/SKILL.md` and `.agents/skills/project-goals/SKILL.md`. Document real constraints, how to start the app and what observable behavior each check protects. Remove placeholder markers from the skills and `AGENTS.md`.
2. Connect the four checks to your own application. Each value is an argument array for a directly executable command. Keep diagnostics and credentials out of reports.
3. Activate the configuration and verify the project.

```sh
scripts/bootstrap --activate
scripts/doctor
scripts/verify.sh
```

Activation validates the configuration, executable availability and agent guidance before writing the initialized flag. The doctor inspects local setup and lists changed framework files. Only verification executes the four checks. Deliberately break an assertion, then run an empty suite in a scratch branch. Both should fail. Restore the checks and verify again.

### Adapter contract

The following example assumes you have written `scripts/check.py` for your application. Keep adapters outside the managed framework files.

```json
{
  "name": "calendar",
  "profiles": ["web", "ai"],
  "checks": {
    "typecheck": ["python3", "scripts/check.py", "typecheck"],
    "lint": ["python3", "scripts/check.py", "lint"],
    "test": ["python3", "scripts/check.py", "test"],
    "live": ["python3", "scripts/check.py", "live"]
  }
}
```

Each command runs at the project root. Have the adapter run the real tool, inspect its results, propagate errors and count completed work. For example, count files type-checked, source files linted, tests passed or successful interactions with the running application. Fail if no work ran, a test failed or anything was skipped.

On success, create the new file named by `FACTORY_REPORT` with exactly these fields. The Python fragment assumes `count` was computed from the tool's actual results.

```python
import json
import os

if type(count) is not int or count <= 0:
    raise SystemExit("No work completed")
with open(os.environ["FACTORY_REPORT"], "x", encoding="utf-8") as report:
    json.dump({
        "check": os.environ["FACTORY_CHECK"],
        "run_id": os.environ["FACTORY_RUN_ID"],
        "sha": os.environ["FACTORY_SHA"],
        "passed": count,
        "failed": 0,
        "skipped": 0,
    }, report)
```

Review the adapter alongside the tests. A report can establish which invocation it belongs to, but the quality of the underlying checks depends on what the adapter actually runs.

## Adopt in an existing repository

From a trusted local template checkout, inspect the target first. An incomplete project returns a nonzero audit status. The audit reads setup files and reports recognizable build manifests without running the target's checks.

```sh
scripts/audit ../calendar
scripts/bootstrap --target ../calendar --name calendar --profile web
cd ../calendar
```

The target directory must already exist. Installation leaves existing `AGENTS.md`, `CLAUDE.md`, `README.md`, workflow files and custom guides in place. It supplies missing starter files and stops on conflicting framework code. If the old project already has its own `scripts/verify.sh`, first move its checks into an application adapter and inspect the resulting diff. Existing projects with a version and inventory use the upgrade path below.

Merge the agent index by hand if you already had instructions. Link every skill in `AGENTS.md`, move any unique Claude guidance there, then make `CLAUDE.md` contain only `@AGENTS.md` and a newline. Review your existing CI rules and add the verification step to the candidate build. Continue with the three configuration steps above. Inspect `git status` for ignored files and confirm CI can run the same commands from a clean clone.

## Preview and apply an upgrade

Use a separate, trusted local checkout of the desired template release. Run the following from the application checkout. Inspect the preview and the upstream changes before applying.

```sh
scripts/upgrade --source ../factory-release
scripts/upgrade --source ../factory-release --apply
git diff
scripts/doctor
scripts/verify.sh
```

The preview writes nothing. The upgrade checks the release version and SHA-256 inventory, including executable bits. It refuses downgrades, differing releases with the same version, unsafe paths, symlinks and source digest mismatches. The inventory detects changes relative to the supplied checkout. Authenticate that checkout separately.

An upstream change to locally edited framework code stops the plan before writing. Compare the two versions, preserve your edits on the branch, reconcile them and retry. Modified skills and documentation stay local. Review their upstream diffs separately. Upgrades leave application configuration, activation, root instructions, README and workflows alone. Removed framework paths need a manual migration. Individual files are replaced atomically. Use Git to restore the branch if a disk error interrupts an upgrade.

### Template maintainers

In the unconfigured template only, bump `.factory-version` using `MAJOR.MINOR.PATCH` followed by a newline. Run `scripts/bootstrap --inventory-only` after all file and mode changes, then review and commit the new `.factory-lock.json` with the release. Run `python3 -I -B -m unittest discover -s factory/tests` and `scripts/verify.sh --template`. Keep project-owned files out of the managed inventory.
