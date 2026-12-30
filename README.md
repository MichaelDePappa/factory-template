# Factory Template

Give your AI coding assistant a way to prove a feature works. If you’re building a booking calendar, can two people reserve the same slot? Factory helps your agent turn questions like that into tests it can run after every change.

**[Open all five copy-ready prompts →](docs/shortcuts.md)**

## Start here

Open an empty folder or your existing project in a coding assistant with file and terminal access. Pick one prompt below. Copy the full text into the chat, then add what you want a user to be able to do.

- [`;factory`](docs/shortcuts.md#start-a-new-project) — Start a new project.
- [`;factoryaudit`](docs/shortcuts.md#audit-and-repair) — Find and fix problems on a branch.
- [`;factoryreview`](docs/shortcuts.md#review-only) — Get a second opinion without edits.
- [`;factoryrelease`](docs/shortcuts.md#check-release-readiness) — Check whether it’s safe to ship.
- [`;factoryupdate`](docs/shortcuts.md#update-factory) — Upgrade Factory in an existing project.

**Have an app already?** Start with [a read-only review](docs/shortcuts.md#review-only). You can copy the prompts without forking this repository or setting up keyboard shortcuts. If you’re reading a project copy, [get the latest prompts here](https://github.com/MichaelDePappa/factory-template/blob/main/docs/shortcuts.md).

## Try a working example

Use a disposable checkout with Git, a POSIX shell and Python 3.11+. The example needs no API key, account, package install or AI subscription.

```sh
git clone https://github.com/MichaelDePappa/factory-template.git factory-demo
cd factory-demo
scripts/bootstrap --example
scripts/bootstrap --activate
scripts/doctor
scripts/verify.sh
python3 factory/examples/temperature/temperature.py 25
```

Look for four type checks, three linted files, three tests, two live CLI calls and `77.0 F`. Try changing the conversion formula and run verification again. The error should block the result. Read the [small example adapter](factory/examples/temperature/check.py) to see where each count comes from.

## Set up a project manually

1. From a trusted factory clone, run `scripts/github create OWNER/REPO` to create a private GitHub repository and request protection on `main`. Check the result and use the printed commands to clone your new project. If you used GitHub’s template button, [apply the rule separately](docs/github.md). For an existing product, use the [non-overwriting installation](docs/setup.md#adopt-in-an-existing-repository) on a branch.
2. Run `scripts/bootstrap --name my-product --profile web --profile ai`. Choose the [profiles](docs/profiles.md) that apply. There are nine, including CLI, library, automation, finance and commerce.
3. Use the [new project prompt](docs/shortcuts.md#start-a-new-project) if you want an agent to finish setup. Review the generated project goals, design principles and four [check adapters](docs/setup.md#adapter-contract). Each adapter must run a real tool or user journey. Add runtime and dependency setup to CI.
4. Run `scripts/bootstrap --activate`, then `scripts/doctor` and `scripts/verify.sh`. Test a failure. Commit the reviewed configuration and run CI on that exact revision.
5. Replace the sample owners in [CODEOWNERS](.github/CODEOWNERS), verify GitHub enforcement with `scripts/github check OWNER/REPO` from the trusted factory clone and configure your deployment checks. Keep the [factory license notice](factory/LICENSE) with reused code. Choose your own project license and update root documents and links.

## What a pass means

[![Factory CI](https://github.com/MichaelDePappa/factory-template/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/MichaelDePappa/factory-template/actions/workflows/ci.yml)
[![Security](https://github.com/MichaelDePappa/factory-template/actions/workflows/security.yml/badge.svg?branch=main)](https://github.com/MichaelDePappa/factory-template/actions/workflows/security.yml)
[MIT license](LICENSE)

The badges above cover the template. A new project starts with a failing check until you describe the product, connect its checks and run them successfully.

| Evidence | What you know |
| --- | --- |
| 0 · Incomplete | Some required evidence is missing or invalid. |
| 1 · Configured | Setup and local prerequisites pass `scripts/doctor`. |
| 2 · Working copy | All four application checks pass locally. Uncommitted changes may be present. |
| 3 · Candidate | `scripts/readiness` also requires a clean checkout without non-ignored untracked files and reruns the checks. GitHub CI compares HEAD to the event SHA. |
| 4 · Preflight | Add `--release DIR/manifest.json` with the candidate's profile-specific JUnit reports. |
| 5 · Deployment | Also supply `--production POST/manifest.json --deployment-id ID` with distinct reports for the actual rollout. |

Levels 1 and 2 describe individual commands. The readiness command reports 0 until the candidate passes, then 3, 4 or 5. A failed requested level always returns a nonzero exit code. None of these commands deploys a product.

An adapter has to return success **and** produce a fresh, matching JSON report with positive work and zero failures or skips. Logging “10 passed” cannot satisfy the gate. A dishonest adapter can still invent a count. Review the adapter, protect the workflow and inspect a real failure before trusting it. See [trust boundaries](SECURITY.md).

## Operating the project

- [Setup and upgrades](docs/setup.md) covers configuration, installing into an existing repo and previewing updates without replacing local decisions.
- [Product brief](docs/product-brief.md) and [architecture](docs/architecture.md) help turn product decisions into concrete tests.
- [Release and recovery](docs/release-checklist.md) explains the difference between passing CI and operating a working deployment.
- [Contributing](CONTRIBUTING.md) explains the upstream tests and [changes since v1](CHANGELOG.md).
- [Agent guide](AGENTS.md) points to 14 focused guides. Codex, Cursor, Claude and other assistants can read the same project rules. Use the checks directly with or without an agent.

## Credits

Built on ideas from [pstack](https://github.com/poteto/plugins/blob/main/pstack/README.md), Lauren Tan's ([@poteto](https://x.com/poteto)) skill pack for coding agents.
