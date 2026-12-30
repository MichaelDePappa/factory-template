# Architecture and decisions

The installer reads a versioned allowlist of files and their digests. It preserves root instructions and workflows in existing projects. A digest detects drift relative to a reviewed release. Verify the source of that release separately.

The verifier checks state, revision, guides and project policy. It invokes four adapters in order. Each receives a fresh temporary report path, random run identifier, kind and candidate commit. A missing, invalid, empty, unsuccessful or skipped result stops verification. Adapter output stays private. Run the underlying tool in a safe local checkout for detailed errors.

The release validator reads a manifest and individual JUnit cases. Each selected profile adds obligations. Production reports require a deployment identity supplied separately by the deployment system. The operator owns artifact provenance, external settings and rollout decisions.

## Record an application decision

Keep decisions beside the code they govern. Give each decision a date, owner, affected users and current status. Describe the boundary, the alternatives considered, a measurable tradeoff and the condition that would reverse the decision. Link to a test or operational rehearsal.

For each input trace its source, parser, authorization decision, persisted data, outgoing destinations and deletion path. For every side effect record retry behavior, limits and compensation. Select the smallest useful layer for enforcement and keep judgment calls in review.
