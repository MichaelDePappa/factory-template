# Release and recovery

## Candidate

- Review the exact diff including dependencies, permissions, deployment configuration and migrations. Record the source SHA and built artifact identity. Confirm branch protections and a previous known-good restore target.
- Run the clean application gate and repository safety checks. Protect the actual deploy path so an automatic host build cannot publish ahead of required checks.
- Inspect accessibility, failure states and performance on the devices users depend on. Keep raw artefacts private. Check the [profile requirements](profiles.md).

## Preflight

The manual workflow checks a reviewed main SHA. For applications, add locked dependency setup and an executable `scripts/collect-release-evidence`. This project-owned command receives the full commit SHA and an empty output directory. It must run or retrieve trusted release tests for this candidate, fail on any error and write `manifest.json` plus JUnit files in that directory. The workflow blocks when the collector is absent. Keep privileged tests separate from pull requests. Do not use privileged secrets on unreviewed code.

Rehearse migration, restore and rollback in an isolated environment. Verify payment, identity, privacy, quota and notification handling as relevant. Decide who can stop the release. Record accepted residual risks and an explicit rollout decision.

## Deployment and recovery

1. Deploy the verified artifact with an approved workflow. Record the immutable deployment ID, timestamp and owner.
2. Exercise the real deployment. Prove access boundaries, critical workflows and alert routing. Store [deployment evidence](profiles.md) separately. Supply the deployment ID from the host and validate with `scripts/readiness`.
3. On failure, stop expansion. Disable the affected feature or roll back to the known-good artifact. Preserve logs privately. Restore data only after checking compatibility, recovery point and impact on newer writes.
4. Verify restored data and user flows, confirm alert recovery and document the timeline. Add a regression test and assign follow-up ownership before closing the incident.
