"""Create a private-by-default GitHub project or verify a specific existing one.

Run from a trusted factory checkout. Never execute code from the target repo.
"""
import argparse
import base64
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

TEMPLATE = "MichaelDePappa/factory-template"
CHECKS = ("Factory verification", "Repository safety")
ACTIONS_ID = 15368  # github.com/apps/github-actions
WORKFLOWS = ("ci.yml", "security.yml")
ROOT = Path(__file__).resolve().parents[1]
QUERY = """
query FactoryTarget($owner: String!, $name: String!) {
  repository(owner: $owner, name: $name) {
    id databaseId nameWithOwner isPrivate isArchived viewerPermission
    branchProtectionRules(first: 1) { totalCount }
    defaultBranchRef {
      name target { oid }
      branchProtectionRule {
        id pattern requiresApprovingReviews requiredApprovingReviewCount
        requiresStatusChecks requiresStrictStatusChecks requiresConversationResolution
        isAdminEnforced allowsDeletions allowsForcePushes
        bypassPullRequestAllowances(first: 1) { totalCount }
        bypassForcePushAllowances(first: 1) { totalCount }
        requiredStatusChecks { context app { databaseId slug } }
      }
    }
  }
}
"""
CREATE = """
mutation FactoryProtect($input: CreateBranchProtectionRuleInput!) {
  createBranchProtectionRule(input: $input) { branchProtectionRule { id pattern } }
}
"""


class Blocked(ValueError):
    pass


class NotFound(Blocked):
    pass


def require(value, message):
    if not value:
        raise Blocked(message)


def api(path, body=None):
    # The authenticated GitHub CLI handles credentials. Never print API bodies,
    # diagnostic output, personal settings or the environment.
    cmd = ["gh", "api", "--hostname", "github.com", "--method", "GET" if body is None else "POST",
           path, "-H", "Accept: application/vnd.github+json"]
    if body is not None:
        cmd += ["--input", "-"]
    env = {k: v for k, v in os.environ.items() if k not in ("GH_DEBUG", "DEBUG", "GH_HOST")}
    env.update(GH_PROMPT_DISABLED="1", GH_PAGER="cat")
    try:
        result = subprocess.run(cmd, input=json.dumps(body) if body is not None else "",
                                capture_output=True, text=True, env=env, timeout=35)
        data = json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        raise Blocked("GitHub CLI unavailable or no valid response. Check gh auth status and the target.") from exc
    if isinstance(data, dict) and (str(data.get("status")) == "404" or
            any(isinstance(e, dict) and e.get("type") == "NOT_FOUND" for e in data.get("errors") or [])):
        raise NotFound("GitHub resource unavailable. Check the name, initialization and access.")
    require(result.returncode == 0 and isinstance(data, dict) and not data.get("errors"),
            "GitHub rejected a request. Check the repository, account plan and administrative access.")
    return data


def validate_name(repo):
    owner, sep, name = repo.partition("/")
    require(sep and re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", owner)
            and re.fullmatch(r"[a-zA-Z0-9_.-]{1,100}", name) and name not in (".", "..")
            and not name.lower().endswith(".git"), "Use an explicit OWNER/REPO on github.com.")
    return owner, name


def snapshot(repo, expected_id=None, private=None):
    owner, name = validate_name(repo)
    result = api("graphql", {"query": QUERY, "variables": {"owner": owner, "name": name}})
    target = result["data"]["repository"]
    require(target and target["nameWithOwner"].lower() == repo.lower()
            and isinstance(target["id"], str) and target["id"]
            and (expected_id is None or expected_id == target["id"]),
            "Repository unavailable, renamed or replaced. Check the requested owner and name.")
    require(type(target["isPrivate"]) is bool and (private is None or target["isPrivate"] is private),
            "Unexpected repository visibility. Inspect GitHub before continuing.")
    require(target["viewerPermission"] == "ADMIN" and target["isArchived"] is False,
            "Use a repository administrator on an active project.")
    return target


def main_ref(target):
    ref = target["defaultBranchRef"]
    require(ref and ref["name"] == "main" and re.fullmatch(r"[a-f0-9]{40}", ref["target"]["oid"]),
            "The default branch must be an initialized main. No branches will be renamed.")
    return ref


def inspect_branch(repo, target):
    ref = main_ref(target)
    branch = api(f"repos/{repo}/branches/main")
    require(branch["name"] == "main" and branch["commit"]["sha"] == ref["target"]["oid"]
            and type(branch["protected"]) is bool, "Branch changed during inspection. Check again.")
    return branch["protected"]


def verify(repo, target):
    rule = main_ref(target)["branchProtectionRule"]
    require(inspect_branch(repo, target), "GitHub reports main is NOT protected. Check private-plan eligibility.")
    require(rule and rule["pattern"] == "main", "No exact classic main rule. Review rulesets separately.")
    for key in ("requiresApprovingReviews", "requiresStatusChecks", "requiresStrictStatusChecks",
                "requiresConversationResolution", "isAdminEnforced"):
        require(rule[key] is True, f"Missing protection: {key}")
    for key in ("allowsDeletions", "allowsForcePushes"):
        require(rule[key] is False, f"Unexpected allowance: {key}")
    for key in ("bypassPullRequestAllowances", "bypassForcePushAllowances"):
        require(rule[key]["totalCount"] == 0, "Review bypass allowances.")
    require(type(rule["requiredApprovingReviewCount"]) is int and rule["requiredApprovingReviewCount"] >= 0,
            "Missing approval policy.")
    checks = rule["requiredStatusChecks"]
    for name in CHECKS:
        sources = [item["app"] for item in checks if item["context"] == name]
        require(len(sources) == 1 and sources[0] and sources[0]["databaseId"] == ACTIONS_ID
                and sources[0]["slug"] == "github-actions", f"Missing or ambiguous GitHub Actions check: {name}")
    # A branch can also be marked protected by unrelated rulesets. Require
    # the classic branch protection endpoint to expose the expected policy.
    active = api(f"repos/{repo}/branches/main/protection")
    require(active["enforce_admins"]["enabled"] is True
            and active["required_status_checks"]["strict"] is True
            and active["allow_deletions"]["enabled"] is False
            and active["allow_force_pushes"]["enabled"] is False
            and active["required_conversation_resolution"]["enabled"] is True
            and active["required_pull_request_reviews"]["required_approving_review_count"] ==
            rule["requiredApprovingReviewCount"], "GitHub did not confirm the active classic policy.")
    active_checks = active["required_status_checks"]["checks"]
    for name in CHECKS:
        require([job.get("app_id") for job in active_checks if job["context"] == name] == [ACTIONS_ID],
                f"Active GitHub Actions binding not confirmed: {name}")
    exemptions = active["required_pull_request_reviews"].get("bypass_pull_request_allowances", {})
    require(not any(exemptions.values()), "Review active pull request bypass allowances.")
    print(f"Verified GitHub protection for {repo}/main. Required approving reviews: {rule['requiredApprovingReviewCount']}.")
    print("Required from GitHub Actions:", ", ".join(CHECKS))


def check_jobs(repo, sha):
    # Initial repositories may have no workflow runs. Accept a byte-for-byte
    # match to this trusted checkout, otherwise require both real job names.
    for filename in WORKFLOWS:
        path = ".github/workflows/" + filename
        try:
            data = api(f"repos/{repo}/contents/{path}?ref={sha}")
        except NotFound:
            break
        if data.get("encoding") != "base64" or base64.b64decode(data["content"]) != (ROOT / path).read_bytes():
            break
    else:
        return
    result = api(f"repos/{repo}/commits/{sha}/check-runs?filter=latest&per_page=100")
    require(result["total_count"] == len(result["check_runs"]), "Incomplete check-run list. Review jobs manually.")
    for context in CHECKS:
        jobs = [j for j in result["check_runs"] if j["name"] == context
                and j["head_sha"] == sha and (j.get("app") or {}).get("id") == ACTIONS_ID]
        require(len(jobs) == 1, f"Confirm exactly one GitHub Actions job named {context} on main first.")


def new_rule(repo_id):
    app = api("apps/github-actions")
    require(app["id"] == ACTIONS_ID and app["slug"] == "github-actions" and app["node_id"],
            "Cannot establish GitHub Actions identity.")
    return {"repositoryId": repo_id, "pattern": "main", "requiresApprovingReviews": True,
            "requiredApprovingReviewCount": 0, "requiresConversationResolution": True,
            "isAdminEnforced": True, "allowsForcePushes": False, "allowsDeletions": False,
            "requiresStatusChecks": True, "requiresStrictStatusChecks": True,
            "requiredStatusChecks": [{"context": label, "appId": app["node_id"]} for label in CHECKS]}


def protect(repo, target):
    ref = main_ref(target)
    if ref["branchProtectionRule"] or inspect_branch(repo, target):
        return verify(repo, target)
    require(target["branchProtectionRules"]["totalCount"] == 0,
            "Other rules already exist. Review them before adding an exact main rule.")
    check_jobs(repo, ref["target"]["oid"])
    spec = new_rule(target["id"])
    current = snapshot(repo, target["id"], target["isPrivate"])
    require(target == current and not inspect_branch(repo, current),
            "Repository changed during inspection. Review it and try again.")
    # Create only. A concurrent rule cannot be replaced with a weaker one.
    result = api("graphql", {"query": CREATE, "variables": {"input": spec}})
    saved = result["data"]["createBranchProtectionRule"]["branchProtectionRule"]
    require(saved["pattern"] == "main" and saved["id"], "Creation was not confirmed. Check before retrying.")
    print("GitHub saved the rule. Checking enforcement separately.")
    fresh = snapshot(repo, target["id"], target["isPrivate"])
    applied = main_ref(fresh)["branchProtectionRule"]
    require(applied and applied["id"] == saved["id"], "Saved rule is not active. Check the plan and branch settings.")
    verify(repo, fresh)


def create_repo(repo, public):
    owner, name = validate_name(repo)
    result = api(f"repos/{TEMPLATE}/generate", {"owner": owner, "name": name,
                 "private": not public, "include_all_branches": False})
    require(result["full_name"].lower() == repo.lower() and type(result["id"]) is int and result["id"] > 0
            and result["private"] is (not public), "GitHub returned an unexpected repository. Check your account.")
    print(f"Created https://github.com/{repo} ({'public' if public else 'private'}).")
    for delay in (0, 1, 2, 4, 8, 10):
        if delay:
            time.sleep(delay)
        try:
            target = snapshot(repo, private=not public)
        except NotFound:
            # Newly generated repositories can take time to appear in GraphQL.
            continue
        if target["defaultBranchRef"]:
            require(target["databaseId"] == result["id"], "Repository identity changed.")
            return target
    raise Blocked("GitHub is still initializing the repository. Check before retrying.")


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, prog="scripts/github", allow_abbrev=False)
    parser.add_argument("action", choices=["create", "protect", "check"])
    parser.add_argument("repo", metavar="OWNER/REPO")
    parser.add_argument("--public", action="store_true", help="create a public repository instead of private")
    args = parser.parse_args(argv)
    validate_name(args.repo)
    require(not args.public or args.action == "create", "--public applies only to creation.")
    require(args.action == "check" or not os.environ.get("GITHUB_ACTIONS"),
            "Run setup locally from a trusted checkout, outside GitHub Actions.")
    if args.action == "check":
        verify(args.repo, snapshot(args.repo))
    else:
        try:
            target = create_repo(args.repo, args.public) if args.action == "create" else snapshot(args.repo)
            protect(args.repo, target)
        except (Blocked, KeyError, ValueError, AttributeError, TypeError, OSError):
            print(f"Protection unconfirmed. Check https://github.com/{args.repo}/settings/branches", file=sys.stderr)
            print(f"If the repository exists, review it, then run scripts/github protect {args.repo}", file=sys.stderr)
            raise
        if args.action == "create":
            print(f"Next: gh repo clone {args.repo} && cd ./{args.repo.split('/')[1]} && git switch -c setup/first-flow")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Blocked as e:
        sys.exit(f"Blocked: {e}")
    except (KeyError, ValueError, AttributeError, TypeError, OSError):
        sys.exit("Blocked: incomplete GitHub response or missing local inputs. Inspect the repository.")
