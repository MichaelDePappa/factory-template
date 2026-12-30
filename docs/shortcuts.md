# Five prompts for your AI coding assistant

1. Open an empty folder or your existing project in a coding assistant that can read files and run commands.
2. **Choose one prompt** below. Use the copy button on its text box and paste it into the chat.
3. Add a sentence about what you want to build or check. Then send it.

- [Start a new project](#start-a-new-project) · `;factory`
- [Audit and repair](#audit-and-repair) · `;factoryaudit`
- [Review only](#review-only) · `;factoryreview`
- [Check release readiness](#check-release-readiness) · `;factoryrelease`
- [Update Factory](#update-factory) · `;factoryupdate`

**On a phone?** If the copy button is hidden, open **Plain text** under your choice, then select all and copy. Each example is outside the copy box.

**First time with an existing app?** Start with [Review only](#review-only) to see what needs attention before anyone changes files.

## Start a new project

Set up the project, write tests and connect the checks. Your assistant can edit files.

`;factory` · [Plain text](https://raw.githubusercontent.com/MichaelDePappa/factory-template/main/docs/prompts/factory.txt)

```text
Bootstrap this project as an autonomous software factory
using the latest version of
https://github.com/MichaelDePappa/factory-template.git
(main branch). Inspect the template, follow its current
installation instructions and record the version and
commit used. Adapt the factory to this project's actual
technology stack, architecture, objectives and
requirements. Establish project-specific goals, design
principles, security standards, testing, CI/CD and release
safeguards. Configure automated repository protections
where authorized. Convert mechanically enforceable rules
into types, schemas, linters and automated tests.
Configure and execute the real verification gate, prove
that intentional failures and empty test suites are
rejected, restore the fixtures and verify again. Never
weaken safeguards or fabricate passing results. Work
autonomously, ask questions only when genuinely necessary,
and follow the factory standards throughout the project's
lifecycle. Keep this project isolated from unrelated
repositories. Do not incur charges, publish or deploy
without authorization.
```

**Example to add**

> Build a booking calendar for a bike shop. A customer can reserve a repair slot and see it after reloading the page.

[Back to all five](#five-prompts-for-your-ai-coding-assistant)

## Audit and repair

Find problems and fix them on a separate branch. For a report without edits, choose [Review only](#review-only).

`;factoryaudit` · [Plain text](https://raw.githubusercontent.com/MichaelDePappa/factory-template/main/docs/prompts/factoryaudit.txt)

```text
Audit and upgrade this existing project against the latest
autonomous software factory standard at
https://github.com/MichaelDePappa/factory-template.git
(main branch). Inspect the current repository and the
latest template. Use the factory's built-in audit and
upgrade procedures. Preserve existing functionality,
documentation, customizations, uncommitted work and
stronger safeguards. Identify and repair gaps in
architecture, agent instructions, skills, security,
authentication, data integrity, types, testing,
performance, CI/CD, deployment protections, monitoring and
release readiness. Shift enforceable prose rules into
automated checks. Work on a separate branch, independently
reproduce defects and add regression tests. Prove that the
verification gate fails closed and that the corrected
application passes. Verify repository protections and
deployment enforcement separately. Report confirmed
findings, changes, evidence and remaining risks. Never
weaken safeguards, fabricate results or access unrelated
projects. Do not incur charges, publish or deploy without
authorization.
```

**Example to add**

> Start with double bookings. Two customers must never be able to reserve the same slot.

[Back to all five](#five-prompts-for-your-ai-coding-assistant)

## Review only

Get an independent second opinion without changing the project. Use a fresh chat and give it the original task and the change to review.

`;factoryreview` · [Plain text](https://raw.githubusercontent.com/MichaelDePappa/factory-template/main/docs/prompts/factoryreview.txt)

```text
Conduct an independent, read-only engineering review of
this project against the latest standards at
https://github.com/MichaelDePappa/factory-template.git
(main branch). Assume previous AI-generated claims may be
incorrect. Independently verify architecture, code
quality, security, authentication, authorization, data
isolation, testing, performance, scalability, AI cost
controls, CI/CD, deployment safeguards and release
readiness. Reproduce verification results and test failure
conditions in an isolated environment. Identify
false-positive checks, hidden assumptions, missing
enforcement and opportunities to automate existing rules.
Rank confirmed findings by severity, provide supporting
evidence, recommended fixes and regression tests. Clearly
separate verified defects from hypotheses. Review only the
specified project and the public factory standard. Do not
modify files, change settings, access unrelated
repositories, incur charges or deploy anything.
```

**Example to add**

> Review the booking fix against the previous version. Try two simultaneous reservations in an isolated test.

[Back to all five](#five-prompts-for-your-ai-coding-assistant)

## Check release readiness

Get a GO or NO-GO recommendation for a specific version. This is a check only. Deploy separately.

`;factoryrelease` · [Plain text](https://raw.githubusercontent.com/MichaelDePappa/factory-template/main/docs/prompts/factoryrelease.txt)

```text
Perform a comprehensive production release readiness
assessment of this project using the latest standards at
https://github.com/MichaelDePappa/factory-template.git
(main branch). Run all applicable verification, security
and release checks against the exact release candidate.
Validate critical user journeys, authentication,
permissions, data isolation, secrets management, payment
processing, AI spending controls, mobile compatibility,
accessibility, performance, error handling, monitoring,
backups, recovery, deployment protections and rollback
procedures where applicable. Confirm that failed checks
prevent unauthorized publication. Require actual evidence
for every passing claim. Identify unresolved risks and
release blockers. Provide a clear GO or NO-GO
recommendation with prioritized remediation steps. Never
fabricate evidence, bypass failed checks, modify
production data or deploy without authorization.
```

**Example to add**

> Test the release candidate in staging. Verify booking, cancellation and rebooking on a phone.

[Back to all five](#five-prompts-for-your-ai-coding-assistant)

## Update Factory

Upgrade an existing Factory installation on a separate branch. Keep product features and custom checks intact.

`;factoryupdate` · [Plain text](https://raw.githubusercontent.com/MichaelDePappa/factory-template/main/docs/prompts/factoryupdate.txt)

```text
Check this project's installed software factory against
the latest version at
https://github.com/MichaelDePappa/factory-template.git
(main branch). Identify the installed version, review
upstream changes and preview the upgrade using the
official factory upgrade procedure. Apply compatible
improvements on a separate branch while preserving
project-specific instructions, functionality,
customizations and stronger safeguards. Resolve conflicts
carefully and flag anything requiring a human decision.
Run the complete verification gate, test failure
conditions and confirm that existing functionality remains
intact. Report the previous version, new version, changes
applied, skipped updates and remaining concerns. Do not
introduce unrelated application changes, incur charges,
publish or deploy without authorization.
```

**Example to add**

> Keep our booking rules and custom calendar tests. Show me what changed in Factory.

[Back to all five](#five-prompts-for-your-ai-coding-assistant)

## Save a keyboard shortcut

Copy the **Plain text** version into the phrase field of your keyboard’s text replacement settings. Enter the short name, such as `;factoryreview`, in the shortcut field. Without a saved text replacement, paste the full prompt every time.

## What a useful answer looks like

Ask the assistant which version it checked, what it ran, what failed and what remains unverified. For the bike shop, a useful result shows whether two simultaneous requests for one slot produced exactly one booking. A chat that cannot access the files or run commands can only suggest steps.

Keep credentials and customer data out of prompts. For GitHub setup, specify the owner and repository and authorize changes separately. Review the diff before pushing, especially if your host deploys automatically.

[Project setup](setup.md) · [GitHub protection](github.md) · [Release checklist](release-checklist.md) · [Factory home](../README.md)
