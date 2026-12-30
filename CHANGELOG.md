# Changelog

## 2.1.0

- Added private-by-default GitHub project creation, automatic protection setup and a read-only checker. Setup preserves existing controls and treats unconfirmed enforcement as a failure.
- Added a warning for unprotected pushes to main, plus [two reusable coding assistant prompts](docs/shortcuts.md).
- CI and readiness now reject non-ignored untracked files before and during verification. Keep real sources tracked. Put generated reports in ignored output directories.
- Existing applications can preview the managed upgrade. Review workflows and owner settings separately. See the [GitHub setup guide](docs/github.md).

## 2.0.0

**Breaking change.** Application verification requires an active, committed state, complete guides and four directly invoked check adapters. Shell fragments, environment activation switches and parsing counts from human output are retired. Existing projects should migrate on a branch, retain previous checks and review the complete diff before activation.

- Added a running example, an offline bootstrapper, project audit and doctor, versioned file inventory, conflict detection and an upgrade preview.
- Added 14 total guides, nine project profiles, candidate checks and distinct release and deployment evidence.
- Added negative tests for invalid state, stale reports, missing inputs, empty work, broken guidance, unsafe configuration and regressions in the example.
- Separated upstream self-tests from application CI. Added history checks, dependency maintenance and manual release preflight.
- Published the reusable framework under the MIT license. Downstream applications keep their own licensing decisions.

For a v1 copy with an existing verifier, preserve the old verifier as an adapter or move it aside after migrating its checks. Resolve any remaining file conflicts manually. Follow [existing project setup](docs/setup.md#adopt-in-an-existing-repository). The versioned upgrade command requires a v2 inventory.
