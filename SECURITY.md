# Security and trust boundaries

Report a suspected vulnerability privately to the maintainer through GitHub private vulnerability reporting when enabled. Otherwise open a minimal issue requesting a private contact route. Keep customer data, credentials, raw logs and reproduction details containing sensitive material out of public threads. Revoke exposed credentials before cleaning history.

## Before using a project

- Review scripts, dependencies, workflows and local Git configuration before running any command from a checkout. Use an isolated worker without production keys or a writable token for pull requests. A command array avoids shell parsing. It cannot prevent code in that command from acting with the runner's privileges.
- A report proves a specific adapter supplied structured results. The adapter and runner must be trusted. Protect changes to tests, profiles, checks, locks, ownership and workflows. A malicious branch can change its own verifier. Require independent review and, where supported, a trusted workflow maintained outside the PR.
- Protect the default branch. Require pull requests, current checks from GitHub Actions, resolved conversations and restrictions on force pushes and deletion. Add independent required approvals when eligible maintainers are available. Replace the sample owners first. Use the [owner setup tool](docs/github.md) from a separate, trusted checkout to configure each project. Never give an unreviewed pull request repository administration credentials.
- CI and candidate readiness reject ordinary untracked files and tracked changes. Ignored dependencies, caches and generated outputs can still affect results. Use fresh checkouts, locked installs and isolated build paths. Require the same verified revision at the deployment host.
- Enable provider secret scanning and dependency alerts. The bundled scanner covers selected text patterns in Git and flags several risky workflow conventions. It is a conservative heuristic. It does not parse arbitrary YAML, analyze binaries, discover every secret or audit installed dependencies. Use a dedicated parser and ecosystem audit too.
- Keep privileges server-side. Validate identity, authorization and user input for each operation. Test cross-account denial, replay, cost limits and failure recovery on disposable data.
- Keep releases in a protected environment on reviewed refs. Bind receipts to the deployed artifact. Use separate credentials for development, staging and production. Protect logs and backups, minimize retention and regularly prove restoration.

The optional maintenance writer is off by default. It can create a branch and draft PR with the repository token. Enable it only on a protected main branch. Treat incoming code as untrusted until reviewed, rerun CI independently and never auto-merge it.
