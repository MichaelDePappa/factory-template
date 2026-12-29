---
name: create-skill
description: Add or edit skills only from recurring friction. Shift left first. Gate skill edits behind blinded A/B evals and periodic ablation.
---

# Create skill

Skills hold durable judgment. They are not a dumping ground for one-off reminders, style nits, or rules that a linter should enforce.

## When to add or edit

Recurring friction means the same class of mistake happened twice. Keep only lessons that still matter in 6 months and change a future decision.

Edit an existing skill, or fix its trigger, before creating a new one.

Do not add a skill because a single session felt messy.

## Enforcement order

When a correction repeats, fix it at the highest level that holds:

1. Architecture
2. Types
3. Lint, with an error that names the fix
4. Test
5. Docs or skill last

Never delete an operational or security prose rule until its code check exists and has failed on a real violation.

## How to write

1. Name the recurring friction in one sentence.
2. Write the smallest rule that would have prevented it.
3. Use valid YAML frontmatter with `name` and `description`.
4. Keep the skill short enough to read before the work starts.
5. List the skill in `AGENTS.md`.

## Blinded A/B eval

Gate every skill add or edit behind a blinded A/B eval:

1. Freeze the tasks and the pass threshold before running.
2. Phrase tasks as ordinary user requests, with no eval hint.
3. Include a control task that should not change, to catch overreaction.
4. Run A (old skills) and B (new skills) on fresh isolated copies.
5. Score with a cross-vendor anonymized judge.
6. Inspect transcripts for leaks and for which files were actually opened.
7. Keep the edit only if B meets the frozen threshold.

If the eval cannot run, do not land the skill edit.

## Ablation pruning

On a schedule, compare full, reduced, and minimal instructions across fresh runs. Set the deletion threshold before running. Drop dead or duplicate prose cleanly.

- If a rule never changes an outcome, delete it.
- If a rule duplicates a type, lint, or test, delete the prose.
- If a skill is unused and the friction is gone, delete the skill.
