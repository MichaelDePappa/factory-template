# Agents

Shared source of truth for Grok Build, Cursor, Claude Code, and Codex.

For any nontrivial task, restate the goal and the problem in your own words before editing.

Always read [design-principles](.agents/skills/design-principles/SKILL.md) and [project-goals](.agents/skills/project-goals/SKILL.md). Load the other four skills only when a trigger below matches.

## Skill triggers

| Skill | Load when |
| --- | --- |
| [design-principles](.agents/skills/design-principles/SKILL.md) | Always |
| [project-goals](.agents/skills/project-goals/SKILL.md) | Always |
| [empirical-research](.agents/skills/empirical-research/SKILL.md) | Unfamiliar code, a new ask, competing designs, or two failed fixes |
| [code-review](.agents/skills/code-review/SKILL.md) | A change is ready to land |
| [perf-analysis](.agents/skills/perf-analysis/SKILL.md) | A speed, memory, IO, or cost claim |
| [create-skill](.agents/skills/create-skill/SKILL.md) | The same class of mistake happened twice, or a skill edit is proposed |

Mechanical rules live in types, linters, and tests. Skills hold durable judgment only.

## Parallel work and merge queue

- One isolated worktree or cloud VM per change. Do not share a working tree across agents.
- Give each subagent a fresh context that points back to this file.
- One writer merges to `main`, in small batches of at most 3. Core changes land solo.
- CI tests the exact commit SHA of the candidate.
- If a batch fails, bisect to the faulty change, land the clean commits, and bounce the faulty one.

## Hard invariants

| Invariant | Enforcing check |
| --- | --- |
| The merge gate fails closed | `scripts/verify.sh` |
| Initialized state is committed, so a forgotten env var cannot skip the gate | `.factory-state` |
| A wired test or live run cannot pass with zero tests or zero work | `scripts/verify.sh` |
| Skills keep valid frontmatter, stay listed here, and have no broken local links | skill integrity in `scripts/verify.sh` |
| After init, required placeholders cannot remain | `scripts/verify.sh` when initialized |

If a change would violate an invariant, stop.

## Memory

This file is the topic index. Link one note per topic only if the skill files cannot hold it. Do not add a separate brain folder or orchestrator.

Day-one kickoff and the existing-repo audit live in [README.md](README.md).
