"""Exercise the real setup policy against a synthetic GitHub API, entirely offline."""
import base64
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import importlib.util
from io import StringIO
from pathlib import Path
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("github_setup", ROOT / "tools/github_setup.py")
gh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gh)
REPO = "fixture/consumer"
SHA = "a" * 40
JOBS = ("Factory verification", "Repository safety")
APP = {"slug": "github-actions", "databaseId": 15368}
GENERATE = "repos/MichaelDePappa/factory-template/generate"


def rule():
    return {
        "id": "rule-id", "pattern": "main", "requiresApprovingReviews": True,
        "requiredApprovingReviewCount": 0, "requiresConversationResolution": True,
        "requiresStatusChecks": True, "requiresStrictStatusChecks": True,
        "isAdminEnforced": True, "allowsForcePushes": False, "allowsDeletions": False,
        "bypassPullRequestAllowances": {"totalCount": 0}, "bypassForcePushAllowances": {"totalCount": 0},
        "requiredStatusChecks": [{"context": label, "app": APP.copy()} for label in JOBS],
    }


class GitHubSetup(unittest.TestCase):
    def setUp(self):
        self.ref = {"name": "main", "target": {"oid": SHA}, "branchProtectionRule": None}
        self.target = {"id": "repo-id", "databaseId": 123, "nameWithOwner": REPO, "isArchived": False,
                       "viewerPermission": "ADMIN", "isPrivate": True, "defaultBranchRef": self.ref,
                       "branchProtectionRules": {"totalCount": 0}}
        self.branch = {"name": "main", "commit": {"sha": SHA}, "protected": False}
        self.generated = {"node_id": "rest-id", "id": 123, "full_name": REPO, "private": True}
        self.saved = rule()
        self.enforced = True
        self.jobs = None
        self.partial = False
        self.writes = []
        self.out = self.enterContext(redirect_stdout(StringIO()))
        self.err = self.enterContext(redirect_stderr(StringIO()))
        self.api = self.enterContext(patch.object(gh, "api", side_effect=self.respond))
        self.enterContext(patch.object(gh.time, "sleep"))
        self.enterContext(patch.dict(gh.os.environ, {}, clear=True))

    def respond(self, path, body=None):
        if path == GENERATE:
            self.writes.append(body)
            return self.generated
        if path == "graphql":
            if body["query"] == gh.QUERY:
                self.assertEqual(body["variables"], {"owner": "fixture", "name": "consumer"})
                return {"data": {"repository": deepcopy(self.target)}}
            self.assertEqual(body["query"], gh.CREATE)
            self.writes.append(body["variables"]["input"])
            self.install(self.saved, self.enforced)
            return {"data": {"createBranchProtectionRule": {
                "branchProtectionRule": {"id": "rule-id", "pattern": "main"}}}}
        self.assertIsNone(body)
        if path == f"repos/{REPO}/branches/main":
            return self.branch.copy()
        if path == f"repos/{REPO}/branches/main/protection":
            return {"enforce_admins": {"enabled": True}, "allow_force_pushes": {"enabled": False},
                    "allow_deletions": {"enabled": False}, "required_conversation_resolution": {"enabled": True},
                    "required_status_checks": {"strict": True, "checks": [
                        {"context": name, "app_id": 15368} for name in JOBS]},
                    "required_pull_request_reviews": {"required_approving_review_count":
                        self.ref["branchProtectionRule"]["requiredApprovingReviewCount"]}}
        if path == "apps/github-actions":
            return {"id": 15368, "slug": "github-actions", "node_id": "actions-node"}
        for name in ("ci.yml", "security.yml"):
            source = ".github/workflows/" + name
            if path == f"repos/{REPO}/contents/{source}?ref={SHA}":
                data = (ROOT / source).read_bytes() if self.jobs is None else b"custom workflow"
                return {"encoding": "base64", "content": base64.b64encode(data).decode()}
        if path == f"repos/{REPO}/commits/{SHA}/check-runs?filter=latest&per_page=100":
            return {"total_count": len(self.jobs) + int(self.partial), "check_runs": self.jobs}
        self.fail(f"Unexpected request {path}")

    def install(self, settings, enforced=True):
        self.ref["branchProtectionRule"] = settings
        self.target["branchProtectionRules"]["totalCount"] = 1
        self.branch["protected"] = enforced

    def blocked(self, command="protect", repo=REPO):
        with self.assertRaises(gh.Blocked):
            gh.main([command, repo])
        self.assertEqual(self.writes, [])

    def test_create_private_and_verify_app_bound_main(self):
        gh.main(["create", REPO])
        generate, protection = self.writes
        self.assertEqual(generate, {"owner": "fixture", "name": "consumer",
                                    "private": True, "include_all_branches": False})
        expected = rule()
        for key in ("id", "bypassPullRequestAllowances", "bypassForcePushAllowances"):
            del expected[key]
        expected["repositoryId"] = "repo-id"
        expected["requiredStatusChecks"] = [{"context": name, "appId": "actions-node"} for name in JOBS]
        self.assertEqual(protection, expected)
        self.assertIn("Verified", self.out.getvalue())

    def test_delayed_repository_does_not_repeat_generation(self):
        def respond(path, body=None):
            if path == "graphql" and not hasattr(self, "retry"):
                self.retry = True
                raise gh.NotFound("initializing")
            return self.respond(path, body)
        self.api.side_effect = respond
        gh.main(["create", REPO])
        self.assertEqual(len(self.writes), 2)
        self.assertIn("Verified", self.out.getvalue())

    def test_renamed_workflow_requires_real_jobs(self):
        def respond(path, body=None):
            if "/contents/" in path:
                raise gh.NotFound("missing")
            return self.respond(path, body)
        self.api.side_effect = respond
        self.jobs = []
        self.blocked()
        self.jobs = [{"name": name, "head_sha": SHA, "app": {"id": 15368}} for name in JOBS]
        gh.main(["protect", REPO])
        self.assertEqual(len(self.writes), 1)

    def test_public_only_when_explicit(self):
        self.target["isPrivate"] = self.generated["private"] = False
        gh.main(["create", REPO, "--public"])
        self.assertIs(self.writes[0]["private"], False)

    def test_generation_identity_mismatch_does_not_protect_another_repo(self):
        self.target["databaseId"] = 456
        with self.assertRaises(gh.Blocked):
            gh.main(["create", REPO])
        self.assertEqual(len(self.writes), 1)

    def test_initialization_timeout_never_repeats_generation(self):
        self.target["defaultBranchRef"] = None
        with self.assertRaises(gh.Blocked):
            gh.main(["create", REPO])
        self.assertEqual(len(self.writes), 1)
        self.assertNotIn("Verified", self.out.getvalue())

    def test_stronger_protection_retained(self):
        stronger = rule()
        stronger["requiredApprovingReviewCount"] = 2
        stronger["requiredStatusChecks"].append({"context": "extra", "app": None})
        self.install(stronger)
        for action in ("protect", "check"):
            gh.main([action, REPO])
        self.assertEqual(self.writes, [])

    def test_missing_or_ambiguous_binding_never_overwritten(self):
        checks = rule()["requiredStatusChecks"]
        for candidate in (checks[:1], checks + checks[:1],
                          [{"context": JOBS[0], "app": None}, checks[1]],
                          [{"context": JOBS[0], "app": dict(APP, databaseId=1)}, checks[1]]):
            with self.subTest(checks=candidate):
                self.install(dict(rule(), requiredStatusChecks=candidate))
                self.blocked()

    def test_weak_or_bypassed_rule_is_not_a_pass(self):
        for key, value in rule().items():
            if isinstance(value, bool) or key.startswith("bypass"):
                with self.subTest(key=key):
                    self.install(dict(rule(), **{key: not value if isinstance(value, bool) else {"totalCount": 1}}))
                    self.blocked("check")

    def test_plan_does_not_enforce_saved_rule(self):
        self.enforced = False
        with self.assertRaises(gh.Blocked):
            gh.main(["create", REPO])
        self.assertEqual(len(self.writes), 2)
        self.assertNotIn("Verified", self.out.getvalue())
        self.assertIn("protect " + REPO, self.err.getvalue())

    def test_branch_protected_by_something_else_is_insufficient(self):
        self.install(rule())
        def respond(path, body=None):
            if path.endswith("/protection"):
                raise gh.NotFound("classic rule inactive")
            return self.respond(path, body)
        self.api.side_effect = respond
        self.blocked("check")
        self.assertNotIn("Verified", self.out.getvalue())

    def test_rest_and_graphql_policy_must_agree(self):
        self.install(rule())
        for key, data in (("required_status_checks", {"checks": []}),
                          ("required_status_checks", {"checks": [{"context": n, "app_id": 17} for n in JOBS]}),
                          ("allow_force_pushes", {"enabled": True}), ("allow_deletions", {"enabled": True}),
                          ("required_conversation_resolution", {"enabled": False}),
                          ("required_pull_request_reviews", {"bypass_pull_request_allowances": {"users": [1]}})):
            def respond(path, body=None):
                result = self.respond(path, body)
                if path.endswith("/protection"):
                    result[key].update(data)
                return result
            with self.subTest(key=key):
                self.api.side_effect = respond
                self.blocked("check")
                self.assertNotIn("Verified", self.out.getvalue())

    def test_read_back_must_match_saved_identity(self):
        self.saved["id"] = "unrelated"
        with self.assertRaises(gh.Blocked):
            gh.main(["protect", REPO])
        self.assertEqual(len(self.writes), 1)
        self.assertNotIn("Verified", self.out.getvalue())

    def test_wrong_owner_access_and_archived(self):
        for key, value in (("nameWithOwner", "other/consumer"), ("viewerPermission", "WRITE"),
                           ("isArchived", True)):
            with self.subTest(key=key), patch.dict(self.target, {key: value}):
                self.blocked()

    def test_refuse_wrong_branch_moving_tip_and_conflicting_policy(self):
        self.blocked("check")
        with patch.dict(self.ref, name="develop"):
            self.blocked()
        with patch.dict(self.branch, commit={"sha": "b" * 40}):
            self.blocked()
        with patch.dict(self.branch, protected=True):
            self.blocked()
        with patch.dict(self.target, branchProtectionRules={"totalCount": 1}):
            self.blocked()

    def test_custom_workflows_require_distinct_current_actions_jobs(self):
        jobs = [{"name": name, "head_sha": SHA, "app": {"id": 15368, "slug": "github-actions"}} for name in JOBS]
        for candidate in ([], jobs[:1], jobs + jobs[:1], [jobs[0], dict(jobs[1], app={"id": 42})],
                          [jobs[0], dict(jobs[1], head_sha="b" * 40)]):
            with self.subTest(jobs=candidate):
                self.jobs = candidate
                self.blocked()
        self.jobs = jobs
        gh.main(["protect", REPO])
        self.assertEqual(len(self.writes), 1)

    def test_truncated_run_list_can_hide_duplicates(self):
        self.jobs = [{"name": name, "head_sha": SHA, "app": {"id": 15368, "slug": "github-actions"}} for name in JOBS]
        self.partial = True
        self.blocked()

    def test_reject_unsafe_paths_and_actions_writes_before_requests(self):
        for repo in ("a/..", "a/b?x", "a/b/c", "/demo"):
            self.blocked("create", repo)
        with patch.dict(gh.os.environ, GITHUB_ACTIONS="true"):
            self.blocked("create")
            self.blocked("protect")
        self.api.assert_not_called()
