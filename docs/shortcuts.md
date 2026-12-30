# Coding assistant shortcuts

Save the text inside each box as a text replacement. Paste it into a coding assistant with access to your project and a terminal. Add one sentence describing your product and the first task a user should be able to complete. Keep private details in your own workspace.

## `;factory` for a new project

```text
Set up this new project using https://github.com/MichaelDePappa/factory-template.git on main. Review it separately and record the commit. If code exists, audit before changing it. Use scripts/github create OWNER/REPO only for an authorized new private repo. Work on a branch. Follow AGENTS.md and docs/setup.md. Bootstrap the right profiles, write project goals and design principles, and wire real build, type, lint, test and live checks into the factory and CI. Activate, run doctor and verify, prove broken and empty tests fail, undo your test changes and rerun. Report evidence, GitHub enforcement and gaps. No spending, publishing or deploying.
```

## `;factoryaudit` for an existing project

This one authorizes local repairs on a branch. For a read-only review replace “Audit and repair” with “Audit only, propose fixes and make no changes” and run any failure demonstrations in a disposable copy.

```text
Audit and repair this repo against https://github.com/MichaelDePappa/factory-template.git on main. Record both commits. Run scripts/audit from a separate reviewed checkout. On a branch, preview upgrades, preserve local work and stronger controls, and fix gaps in docs, skills, types, tests, CI and deploy checks. Automate rules where practical. Prove scripts/verify.sh rejects a broken test and an empty suite, restore your fixtures and rerun. Check GitHub enforcement separately. Report fixes, evidence and open risks. Never claim a check you couldn't run. No spending, publishing or deploying.
```

## What to expect

- The agent works in your project. The upstream factory stays separate. A chat without file access or a terminal can propose a plan and identify missing evidence.
- Supply the exact owner and repository name if you want GitHub setup. For an existing project, authorize [protection setup](github.md) separately. Use `scripts/github check OWNER/REPO` to inspect without changing settings.
- Ask for the revision, real counts, failed controls, final verification, remaining risks and rollback. A local result, a CI run, an enforced branch rule and a production deployment each require their own evidence.
- Review changes before pushing. A push can trigger an automatic deployment. Keep private reports, access tokens and provider credentials out of the template and public discussions.
