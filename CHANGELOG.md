# Changelog

## 2.0.0

**Breaking change.** Application verification requires an active, committed state, complete guides and four directly invoked check adapters. Shell fragments, environment activation switches and parsing counts from human output are retired. Existing projects should migrate on a branch, retain previous checks and review the complete diff before activation.

- Added a running example, an offline bootstrapper, project audit and doctor, versioned file inventory, conflict detection and an upgrade preview.
- Added 14 total guides, nine project profiles, candidate checks and distinct release and deployment evidence.
- Added negative tests for invalid state, stale reports, missing inputs, empty work, broken guidance, unsafe configuration and regressions in the example.
- Separated upstream self-tests from application CI. Added history checks, dependency maintenance and manual release preflight.
- Published the reusable framework under the MIT license. Downstream applications keep their own licensing decisions.

For a v1 copy with an existing verifier, preserve the old verifier as an adapter or move it aside after migrating its checks. Resolve any remaining file conflicts manually. Follow [existing project setup](docs/setup.md#adopt-in-an-existing-repository). The versioned upgrade command requires a v2 inventory.
