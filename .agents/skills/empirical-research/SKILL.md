---
name: empirical-research
description: Vet new asks, unfamiliar code, and competing designs against primary sources and a falsifying prototype before committing to a build.
---

# Empirical research

Do not commit to a build on a hunch, a blog summary, or an untested analogy.

## When to use

Use this skill when the ask is new, the approach is unproven, a dependency is unfamiliar, two designs both look plausible, or two fixes already failed.

Skip a long study when the change is a local edit already covered by types, tests, and `design-principles`.

## Unfamiliar code

- For "how", trace one flow from input to output in the actual source.
- For "why", read the commits and PRs that introduced and later changed it.
- Separate observed facts from inferences. Say what the record does not answer.

## Steps

1. Restate the ask as a falsifiable claim: what would be true if this idea works, and what observation would kill it.
2. Check `design-principles`. If the idea breaks an invariant, stop. If it fights a default, name the default and the reason to override it.
3. Check `project-goals`. If the idea does not serve a listed goal, park it.
4. Read primary sources: official docs, specs, source, release notes, and measured behavior.
5. Answer one stated decision with the smallest prototype that can fail. Keep it in a scratch directory and discard it afterward.
6. For closely matched, costly or irreversible options, compare two isolated prototypes with the same brief and independent scoring. Prefer cross-vendor review when available. Record any limitation. Use one reversible experiment for smaller decisions.
7. Commit to a build only after the claim survives, or after the remaining risk is named and accepted against the goals.

## Failed fixes

After 2 failed fixes that share an assumption, write that assumption down and test it before attempting a third fix.

## Output

- Claim
- Facts observed, then inferences
- Prototype and result
- Decision: build, revise, or drop
- Residual risk

Do not open a large implementation branch to see if it works.
