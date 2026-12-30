# factory-template

Starter template for a verification-driven software factory. New projects begin here so Grok Build, Cursor, Claude Code, and Codex all read the same setup from commit one.

## What you get

- `.agents/skills/`: six starter skills for judgment that code cannot enforce
- `AGENTS.md`: shared root index, skill triggers, and merge rules
- `CLAUDE.md`: `@AGENTS.md`, so Claude Code loads the same source with no second copy
- `.factory-state`: committed init flag (`FACTORY_INITIALIZED=0` until kickoff)
- `scripts/verify.sh`: fail-closed verification gate
- `.github/workflows/ci.yml`: runs the gate on the exact commit SHA

## Start a new project

1. Create a new repository from this template.
2. Clone it and open it in your agent tool of choice.
3. Paste the day-one kickoff prompt below. For an existing repo, use the audit prompt instead.
4. After kickoff, set `FACTORY_INITIALIZED=1` in `.factory-state` and wire the hooks in `scripts/verify.sh`.
5. Confirm `scripts/verify.sh` fails closed, then start feature work.

On this template repo, `.factory-state` keeps `FACTORY_INITIALIZED=0`, so `scripts/verify.sh` passes with the starter hooks. After kickoff, an unwired hook fails closed. The env var `FACTORY_INITIALIZED` can override the committed value when you need a one-off run.

## Day-one kickoff prompt

```
Restate the goal and the problem in your own words before editing.
Read AGENTS.md, then design-principles and project-goals. Load the other skills only when their triggers match.
Inspect the repo before asking me anything. Reserve at most 5 questions, and only for decisions a human must make.
Fill the TODOs in design-principles and project-goals with this project's invariants, defaults, ranked goals, feature map, and how to run the app.
Wire real typecheck, lint, test, and live commands into scripts/verify.sh. Test and live commands must fail on zero tests or zero work.
Flip FACTORY_INITIALIZED to 1 in .factory-state.
Once only: plant a failing check and confirm scripts/verify.sh fails. Then run a zero-test command and confirm scripts/verify.sh fails. Restore the real hooks.
Run scripts/verify.sh and show the real output. Do not start feature work until the gate is real.
```

## Existing-repo audit prompt

```
Restate the goal and the problem in your own words before editing.
Inspect recent commits, reverts, and review comments for mistakes that happened twice.
Shift each repeated class left: architecture, then types, then lint, then tests. Keep prose only for judgment.
Distill the surviving judgment into design-principles and project-goals. Keep AGENTS.md as the topic index.
Wire scripts/verify.sh, flip .factory-state to initialized, and prove the gate fails closed.
```

## Local verify

```
scripts/verify.sh
```

To prove the initialized gate without flipping the committed flag:

```
FACTORY_INITIALIZED=1 scripts/verify.sh
```

## Credits

Built on ideas from [pstack](https://github.com/poteto/plugins/blob/main/pstack/README.md), Lauren Tan's ([@poteto](https://x.com/poteto)) skill pack for coding agents.
