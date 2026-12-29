---
name: design-principles
description: Durable tradeoffs, defaults, and hard invariants. Read before design, implementation, or review.
---

# Design principles

Durable judgment lives here. Mechanical rules belong in types, linters, and tests.

Replace TODOs on day one. Keep a default only if it settles a real disagreement.

## Hard invariants

These never yield to convenience, deadlines, or local optimization.

- TODO: invariant 1 (example: user data never leaves the trust boundary unencrypted)
- TODO: invariant 2

If a change would violate an invariant, stop.

## Defaults

- Runtime: TODO
- Persistence: TODO

If a default is wrong for this case, name the default, the reason, and the evidence that would reverse the call.

## Principles

Keep or delete these starters on day one. Each line is: name, the decision it controls, and one failure it prevents.

1. **Define data shapes before logic.** Controls: what types and records exist before any function is written. Prevents: logic that invents a second, conflicting shape mid-change.
2. **Give each piece of state one owner.** Controls: which module may write a value. Prevents: two writers drifting apart and overwriting each other.
3. **Validate at boundaries.** Controls: where untrusted input is parsed. Prevents: internal code re-checking, or trusting, raw input.
4. **Delete old paths after migrating callers.** Controls: when a migration is finished. Prevents: the next agent copying the leftover path.
5. **Fix root causes.** Controls: whether a symptom patch is allowed. Prevents: the same defect returning under a new name.

## Shift left

Once an invariant is enforceable in code, move it into a type, lint, or test. Verify the check fails on a real violation. Then delete the prose rule.
