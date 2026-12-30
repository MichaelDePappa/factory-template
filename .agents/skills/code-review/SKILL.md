---
name: code-review
description: Independent review of a change. Fresh context, live repros only, 1 to 2 rounds. Never self-review.
---

# Code review

The author never reviews their own work. Missing or empty review means no approval.

## Setup

1. The builder runs the app gate or the upstream template self-tests for a factory change.
2. Give the reviewer a fresh context with only the original task, the diff, `design-principles`, and `project-goals`. Withhold builder chat and justification.
3. Prefer a different model vendor. Note when only the same vendor was available.
4. Default to 1 reviewer. Use 2 blinded reviewers for core, risky, or competing changes.
5. The reviewer does not rewrite the change. Findings go back to the builder.

## Live run

The reviewer must run base and candidate as a user in its own worktree.

- Reproduce the reported failure, or confirm the missing behavior, on the base.
- After the fix, rerun the same repro on the candidate and confirm it is gone.
- Check nearby paths that share the same state, data, or contract.
- If the issue cannot be reproduced, say so. Do not invent a defect.

## What blocks

Attach the exact safe command, actual output and expected output. For risks involving live data or money use a controlled reproduction. Do not replay harmful operations. Mark missing mandatory evidence as a release hold. Keep untested hypotheses separate.

Block on:

- A failing test, typecheck, lint, or `scripts/verify.sh`
- A reproduced bug, crash, data loss, or security break
- A violated hard invariant from `design-principles`
- A missed verification bar from `project-goals`

Do not block on style taste, speculative risk, or a rewrite the reviewer would have preferred. Do not block on a preexisting issue unless the change newly reaches it or copies it.

## Verdict

Tie the verdict to the exact commit or patch under review.

- Round 1: full independent review.
- Round 2: only if round 1 blocked, and only to confirm the fix.
- Stop after 2 rounds. If a live repro remains, fail closed and report it.

Convert a finding that repeats into an automated check.
