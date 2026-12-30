---
name: project-goals
description: Ranked success criteria, verification bars, feature map, and how to run the app. Read before planning or declaring done.
---

# Project goals

A goal is real only if a check can pass or fail it. Vague aims stay out of this file.

Replace every TODO on day one.

## Priority order

When goals conflict, the higher row wins.

1. TODO: first priority (example: correctness)
2. TODO: second priority
3. TODO: third priority

## Goals and bars

| Goal end-state | Baseline | Target | Observable pass/fail |
| --- | --- | --- | --- |
| TODO: project outcome | TODO | TODO | TODO: command or live check |
| TODO: subsystem outcome | TODO | TODO | TODO |
| TODO: reliability or security bar | TODO | TODO | TODO |

A goal with no bar is not a goal yet. Update a goal only when the success condition itself changed.

## Feature map

| Flow | How the user reaches it | Command that drives it | Visible result or side effect |
| --- | --- | --- | --- |
| TODO | TODO | TODO | TODO |
| TODO | TODO | TODO | TODO |
| TODO | TODO | TODO | TODO |

Cover the top three to five user flows. For a library, drive the public API from a clean consumer. For a CLI, run the installed command and check output and exit status.

## Running the app

- Launch: TODO
- Readiness: TODO
- Drive: TODO
- Evidence: TODO
- Cleanup: TODO

## Done

During setup, build a minimal runnable path and its tests before activation. Declare the workflow complete only after live proof in the running product. A green compile or cached output does not count. Never weaken a check to pass.

If a task does not move a listed goal, do not start it without an explicit non-goal exception.
