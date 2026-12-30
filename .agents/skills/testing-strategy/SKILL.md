---
name: testing-strategy
description: Use when adding a feature, repairing a regression, choosing test scope or investigating flaky checks.
---

# Testing strategy

1. State the user-visible failure and the observation that would disprove the fix. Reproduce it first when possible.
2. Test decision logic with small examples, contracts at real boundaries and the critical journey through the built product. Use a sandbox for external effects.
3. Cover the nearest dangerous alternative, such as a second user, duplicate request, interrupted write or exhausted limit. Assert the resulting state and any forbidden side effects.
4. Make time, random seeds and data ownership reproducible. When a check flakes, preserve the first failure and isolate its cause before adding retries.

Demonstrate that a known bad result fails. Report commands, observed counts and untested paths. Derive the counts from the runner or measured effects.
