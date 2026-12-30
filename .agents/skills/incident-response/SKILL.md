---
name: incident-response
description: Use during outages, data loss, suspected exposure, failed releases or incident follow-up.
---

# Incident response

1. Record the first observed time, affected users and current impact. Assign one coordinator. Separate confirmed observations from hypotheses in a timestamped log.
2. Preserve relevant evidence with restricted access. Limit impact using an authorized, reversible action such as pausing a worker or reverting a rollout.
3. Check recovery through the affected user journey and relevant signals. Reconcile pending work, missed writes and duplicates before resuming queued operations.
4. Prepare an update with impact, action taken, remaining uncertainty and the next update time. Use the established escalation and communication channels.

After recovery, reconstruct the timeline. Assign the smallest prevention or detection change to an owner and describe how the team will prove it works.
