---
name: deployment
description: Use when changing build artifacts, infrastructure, runtime configuration, delivery pipelines or release procedures.
---

# Deployment

1. Identify the candidate commit, immutable artifact, target environment and owner. Verify the intended configuration and permission scope without printing secrets.
2. Test the built artifact on an isolated target with realistic dependencies. Exercise readiness, a critical transaction and a dependency failure.
3. Decide which signal stops rollout, who can act and whether recovery means rollback or a forward repair. Rehearse recovery with the proposed data migration.
4. For an authorized rollout, limit initial exposure. Compare results with the prior version before expanding and stop if the agreed limit is crossed.

Record the artifact identity, observations and recovery command. A successful build alone gives no evidence about target health.
