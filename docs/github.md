# Create a protected GitHub project

Use a separate, trusted checkout of the factory, Python 3.11+, Git and an authenticated [GitHub CLI](https://cli.github.com/). Review the source before using administrator access. Substitute your GitHub owner and repository name for `OWNER/REPO`.

```sh
git clone https://github.com/MichaelDePappa/factory-template.git factory-source
cd factory-source
git rev-parse HEAD
gh auth status --hostname github.com
scripts/github create OWNER/REPO
```

This creates a **private** repository from the public template's default branch, applies a classic protection rule to `main`, then checks the result. Use `--public` only for a project you intend everyone to see. No command upgrades a plan, changes an existing repo's visibility or deletes a repository.

Follow the printed clone and branch commands, then [configure the application](setup.md#start-a-project). The new project should fail verification until it has its own goals, adapters and active configuration. Replace the sample CODEOWNERS with your own reviewers. Check the application license and links before sharing.

## Existing repositories and the GitHub website

[Use this template](https://github.com/MichaelDePappa/factory-template/generate) copies files. Apply protection separately when you create a repo there or adopt the factory in an existing project. Run these commands **from the trusted factory source**. Local bootstrap, audit and upgrade commands do not change GitHub settings.

```sh
# Inspect only. A missing or unconfirmed rule produces a nonzero exit.
scripts/github check OWNER/REPO
# With the owner's permission, add a missing rule and verify it.
scripts/github protect OWNER/REPO
```

- The default branch must be an initialized `main`. The GitHub account must have admin access. Use your local CLI session. The tool refuses writes in GitHub Actions. Do not store an admin token in a workflow.
- The rule requires a pull request, resolved conversations, an up-to-date branch, and both **Factory verification** and **Repository safety** from GitHub Actions. It applies to admins and blocks force pushes and deletion. It starts with zero required approving reviews for solo maintainers. Teams should add independent approvals.
- Setup accepts the matching starter workflows or verifies the job names and provider on the current commit. Review custom workflows for meaningful tests and ensure both jobs run on all pull requests. Avoid duplicate names and filters that suppress a required job.
- An existing policy is never replaced. The checker accepts additional required jobs or approvals. A conflicting rule, ruleset-only protection, missing access, or inconsistent responses require separate review. The checker compares the effective classic rule and branch state through GitHub APIs. It does not attempt a destructive push.
- The push workflow warns when GitHub reports an unprotected main branch. This warning cannot inspect every setting. Run the check command again after plan, workflow or policy changes.

## If setup stops

Creation and protection are separate GitHub requests. If a request times out, check the target in GitHub first. If it exists, keep it and resume with `protect`. If GitHub requires recent checks, configure the app and run both workflows successfully before retrying. For a custom policy compare the required settings manually and retain stronger controls.

GitHub Free supports protection on public repositories. Private repositories require a [supported GitHub plan](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches). A saved rule can be inactive. Keep your project private and report the gap until GitHub confirms enforcement.

Configure the deployment host separately. Require verification of the same commit before production publishing. Branch protection alone cannot control independent deploys, manual uploads or hosting credentials.
