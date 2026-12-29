---
name: perf-analysis
description: Measure performance with a stated claim, a separate profiling run, live counters, and interleaved ABBA. Do not make unmeasured claims.
---

# Performance analysis

A performance claim is allowed only after a measured before/after check. Opinion, profiler screenshots without numbers, and single-run timings are not evidence.

## When to use

Use this skill before claiming a change is faster, slower, cheaper, or lighter, and before accepting a perf regression or a perf optimization.

If the change cannot affect runtime, memory, IO, or cost, skip this skill.

## Before running

Write the expected claim and the decision-changing threshold. Example: export p50 drops by at least 20 percent on the 60k-row dataset.

## Method

1. Name the metric, workload, and environment.
2. Run a separate profiling pass to identify the limiter. Do not report that pass as the result.
3. Use production settings on both sides: release builds, production flags, warm or cold caches as production sees them.
4. Capture error counts and live work counters that prove the work ran inside the measured region.
5. Interleave ABBA with at least 5 runs per side (3 ABBA cycles): A, B, B, A, then repeat.
6. Report median, range, limiter, and end-to-end effect for A and B.

## Verdict

- faster, slower, or no measured change, when the limiter is named and both sides are tuned
- inconclusive when the limiter is unknown, one side is untuned, or error or work counters are missing

If counters disagree with timers, investigate the disagreement. Do not blindly trust either number.

If the delta sits inside the noise, the result is no measured change.

## Optimization order

1. Remove unnecessary work
2. Cache
3. Do less
4. Defer

Freeze the harness before iterating. Fully revert a change that does not beat noise.

If measurement cannot run, say the claim is unverified. Do not ship the claim.
