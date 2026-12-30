---
name: database-design
description: Use when changing schemas, persistence, transactions, tenant boundaries, retention or migrations.
---

# Database design

1. Name each record's owner, lifetime and invariants. Put uniqueness, references and atomicity where concurrent writers share enforcement.
2. Trace the busiest read and write at realistic sizes. Inspect query plans before trading write cost for an index.
3. For a rolling migration, add compatible fields first. Backfill in resumable batches, reconcile counts and values, switch readers, then retire old fields after the rollback window.
4. Replay a duplicate request and interrupt a transaction. Rehearse the upgrade and restoration against disposable data with realistic edge cases.

Show what survives a retry or rollback, how long the change locks writes and which evidence permits destructive cleanup.
