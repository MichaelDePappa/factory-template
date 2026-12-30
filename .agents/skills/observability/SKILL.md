---
name: observability
description: Use when adding a service, background job, external dependency, dashboard, alert or operational diagnostic.
---

# Observability

1. Start with a user symptom. Pick a success measure, a latency or freshness target and a time window. Include partial failures and queue backlog where relevant.
2. Trace a single operation across boundaries with a safe correlation identifier. Keep labels bounded and exclude request bodies, secrets and personal identifiers.
3. Give each alert a threshold, affected audience, owner and first useful action. Route low-urgency trends to a dashboard.
4. Induce a controlled failure in a test environment. Prove the signal changes, leads to the right operation and clears after recovery.

Show the query or diagnostic, the observed change and the response it should trigger.
