# Project profiles and release evidence

Choose every profile that describes the product in `factory/project.json`. For example, a browser storefront with generated product descriptions would use `"profiles": ["web", "commerce", "ai"]`. Keep the existing project name and four check commands. Revisit this selection when the product gains a new interface, sensitive data or authority.

| Profile | Select for | Additional release checks |
| --- | --- | --- |
| [web](../factory/profiles/web.json) | Browser journeys | UX, accessibility, browser data, uploads, performance |
| [ai](../factory/profiles/ai.json) | Model output or tool selection | Evaluation and safety, data boundaries, spending limits |
| [finance](../factory/profiles/finance.json) | Balances, transfers or financial records | Exact amounts, audit history, account privacy |
| [enterprise](../factory/profiles/enterprise.json) | Organizations and delegated roles | Tenant isolation, audit history, data lifecycle |
| [commerce](../factory/profiles/commerce.json) | Orders, billing or fulfillment | Checkout recovery, totals, payment and customer privacy |
| [internal](../factory/profiles/internal.json) | Staff tools and privileged workflows | Role enforcement, audit history, exports and retention |
| [automation](../factory/profiles/automation.json) | Unattended work or integrations | Replay, quotas, service identity and payload handling |
| [library](../factory/profiles/library.json) | Imported packages and public APIs | Consumer compatibility, installed distribution |
| [cli](../factory/profiles/cli.json) | Command-line tools | Terminal and scripting contracts, platform compatibility |

Every profile also needs security, deployment, monitoring and recovery evidence before release. Adapt the exercise to the product. For a package, install the built distribution in a clean consumer, observe diagnostics from an incompatible input and rehearse reverting to the previous package. For a service with persistent data, rehearse migration and restoration on disposable data and verify records after rollback.

## Pull requests

Run these commands from the Git root with Python 3.11 or later.

```sh
python3 -I factory/policy.py
python3 -I factory/policy.py --requirements
```

The first command checks the project shape, distinct profile IDs, selected definitions, unresolved Git merges, tracked environment filenames and several high-confidence credential patterns in the index and working tree. The second prints the applicable release criteria without requiring reports. Neither command executes the project's test suite. Keep running `scripts/verify.sh` for normal verification.

Keep `.env` and `.env.*` local. Only sanitized files ending in `.example`, `.sample` or `.template` are allowed in Git. To keep an existing local file, use `git rm --cached -- path/to/.env` and add its path to `.gitignore`. Revoke and rotate exposed credentials. The scan covers common private-key headers and selected token formats in tracked text. It misses other formats, binary content, untracked files and history. Keep provider-side secret scanning enabled where available.

## Release candidates

Run the full gate first. In a clean checkout of the same commit, generate fresh JUnit XML from the actual release tests. Store reports outside the checkout or in an ignored directory. Keep raw logs, visual reviews and sensitive artifacts in an access-controlled location.

1. Use `python3 -I factory/policy.py --requirements` to get control names and exercises. Each line needs a distinct test case. Combine repeated names into one report, such as separate browser and model privacy tests in `data.xml`.
2. Configure the runner to name each suite `factory.<control>.<full-commit-id>`. Use `git rev-parse HEAD` for the commit ID. Preserve the runner's exit status. Generate reports only from that candidate.
3. Write a manifest with that commit ID and exactly one relative filename per required control. This example shows the shape for a CLI. Replace the illustrative commit ID with the actual value.

```json
{
  "commit": "0123456789abcdef0123456789abcdef01234567",
  "reports": {
    "security": "security.xml",
    "deployment": "deployment.xml",
    "monitoring": "monitoring.xml",
    "recovery": "recovery.xml",
    "cli-contract": "cli-contract.xml",
    "compatibility": "compatibility.xml"
  }
}
```

4. Validate the bundle in the release job.

```sh
python3 -I factory/policy.py --release build/evidence.json
```

Each report must be UTF-8 XML within the manifest directory, at most 16 MiB, with one `testsuite` and direct `testcase` children. A single `testsuites` wrapper is allowed. Each case needs a name and a unique combination of class and name across the bundle. Failures, errors, skips, disabled cases, inconsistent totals and summary-only reports fail the check.

The validator checks the report structure, scope and recorded outcomes. It cannot authenticate a report, inspect the quality of its assertions or prove a test exercised the right deployment. Generate artifacts in a trusted job, review the tests and verify that deliberately breaking the behavior makes the check fail. Include human review of keyboard use, visual quality and recovery procedures where those judgments matter. A green report never authorizes a production change on its own.

## Post-deployment evidence

After an authorized deployment, obtain its unique ID from the trusted deployment system. Use a fresh ID for each deployment, including redeployments of the same commit. IDs must start with an ASCII letter or digit and contain at most 128 ASCII letters, digits, underscores or hyphens.

Run deployment-safe checks against the deployed artifact. Preserve the same manifest structure and commit, but store the new reports in a separate directory. Configure the runner to name every production suite `factory.production.<deployment-id>.<control>.<full-commit-id>`. A copied preflight suite or a suite from another deployment fails validation.

```sh
scripts/readiness --release build/preflight/evidence.json \
  --production build/postdeploy/evidence.json --deployment-id "$DEPLOYMENT_ID"
```

Pass the expected ID from the deployment job independently of the reports. Suite names establish which deployment the reports claim to cover. Keep the job and its artifacts protected because this check cannot authenticate their origin.
