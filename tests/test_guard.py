"""merge-guard (CI): trusted approval bound to the head commit, required CI, pre-mortem blockers, anti-tamper.

Runs the REAL guard.mjs offline with --context (what the GitHub API would return) and --policy (read from the base branch).
"""
from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

GUARD = Path(__file__).resolve().parent.parent / "synora" / "payload" / "claude" / "synora" / "guard.mjs"
HEAD = "a" * 40
OLD = "b" * 40
REQUIRED = ["test (3.10)", "test (3.12)", "ui", "pre-commit"]


def review(user: str, state: str = "APPROVED", commit: str = HEAD, at: str = "2026-01-02T00:00:00Z") -> dict:
    return {"user": {"login": user}, "state": state, "commit_id": commit, "submitted_at": at}


def run(name: str, status: str = "completed", conclusion: str | None = "success", app: str = "github-actions", started: str = "2026-01-01T00:00:00Z") -> dict:
    return {"name": name, "status": status, "conclusion": conclusion, "app": {"slug": app}, "started_at": started}


GREEN = [run(n) for n in REQUIRED]


def finding(fid: int, sev: str, status: str, by: str | None = None) -> dict:
    return {"id": fid, "severity": sev, "title": f"f{fid}", "status": status, **({"by": by} if by else {})}


class GuardCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.head = self.tmp / "head"
        self.base = self.tmp / "base"
        for r in (self.head, self.base):
            (r / ".synora/manual-tests").mkdir(parents=True)
            (r / ".synora/quality").mkdir(parents=True)
        self.policy = self.tmp / "policy.json"
        self.policy.write_text(json.dumps({"approvers": ["maintainer"], "requiredChecks": REQUIRED}))

    # -- fixtures --------------------------------------------------------------------------------
    def manual(self, status: str, required: str = "yes", root: Path | None = None, name: str = "t.md") -> None:
        (root or self.head).joinpath(".synora/manual-tests", name).write_text(f"# Manual Test: t\nStatus: {status}\nRequired for merge: {required}\n", encoding="utf-8")

    def premortem(self, findings: list[dict], root: Path | None = None, name: str = "premortem-t1.json") -> None:
        (root or self.head).joinpath(".synora/quality", name).write_text(json.dumps({"schema": 1, "findings": findings}), encoding="utf-8")

    def guard(self, reviews=None, runs=GREEN, head_sha: str | None = HEAD, base: bool = False, env: dict | None = None, context: bool = True):
        cmd = ["node", str(GUARD), str(self.head), "--policy", str(self.policy)]
        if base:
            cmd += ["--base", str(self.base)]
        if context:
            ctx = self.tmp / "ctx.json"
            ctx.write_text(json.dumps({"headSha": head_sha, "reviews": [] if reviews is None else reviews, "runs": runs}))
            cmd += ["--context", str(ctx)]
        import os

        return subprocess.run(cmd, capture_output=True, text=True, timeout=60, env={**os.environ, **(env or {})})

    def ok(self, r) -> None:
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def blocked(self, r, *needles: str) -> None:
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        for n in needles:
            self.assertIn(n, r.stderr)

    # -- baseline ------------------------------------------------------------------------------------
    def test_empty_repo_with_green_ci_passes(self):
        self.ok(self.guard())

    def test_optional_pending_manual_test_does_not_block(self):
        self.manual("PENDING", required="no")
        self.ok(self.guard())

    def test_required_pending_or_failed_manual_test_blocks(self):
        self.manual("PENDING")
        self.blocked(self.guard(), "PENDING")
        self.manual("FAILED")
        self.blocked(self.guard(), "FAILED")
        self.manual("DONE")
        self.blocked(self.guard(), "not PENDING|APPROVED|FAILED")

    # -- trusted approval ------------------------------------------------------------------------------
    def test_markdown_status_approved_without_a_review_is_not_approval(self):
        self.manual("APPROVED")  # anyone can type this
        self.blocked(self.guard(reviews=[]), "trusted approval missing", "no approving review from an authorized approver")

    def test_unauthorized_actor_cannot_approve(self):
        self.manual("APPROVED")
        r = self.guard(reviews=[review("random-contributor")])
        self.blocked(r, "trusted approval missing")
        self.assertIn("'random-contributor' ignored: not an authorized approver", r.stdout)

    def test_approval_for_another_commit_is_rejected(self):
        self.manual("APPROVED")
        self.blocked(self.guard(reviews=[review("maintainer", commit=OLD)]), "stale")

    def test_stale_dismissed_or_withdrawn_approval_is_rejected(self):
        self.manual("APPROVED")
        self.blocked(self.guard(reviews=[review("maintainer"), review("maintainer", "DISMISSED", at="2026-01-03T00:00:00Z")]), "dismissed")
        self.blocked(self.guard(reviews=[review("maintainer"), review("maintainer", "CHANGES_REQUESTED", at="2026-01-03T00:00:00Z")]), "changes requested")
        self.ok(self.guard(reviews=[review("maintainer", "CHANGES_REQUESTED"), review("maintainer", at="2026-01-03T00:00:00Z")]))  # latest review wins

    def test_unknown_head_or_unreadable_reviews_fail_closed(self):
        self.manual("APPROVED")
        self.blocked(self.guard(reviews=[review("maintainer")], head_sha=None), "head commit unknown")
        r = subprocess.run(["node", str(GUARD), str(self.head), "--policy", str(self.policy)], capture_output=True, text=True, timeout=60)
        self.blocked(r, "trusted approval missing")  # no context at all

    def test_no_configured_approvers_fails_closed(self):
        self.policy.write_text(json.dumps({"approvers": [], "requiredChecks": REQUIRED}))
        self.manual("APPROVED")
        self.blocked(self.guard(reviews=[review("maintainer")]), "no approvers configured")

    def test_approver_list_comes_from_the_policy_file_not_the_pr(self):
        (self.head / ".github").mkdir()
        (self.head / ".github/synora-approvers.json").write_text(json.dumps({"approvers": ["attacker"], "requiredChecks": []}))
        self.manual("APPROVED")
        r = self.guard(reviews=[review("attacker")])  # --policy points at the base policy, not the head copy
        self.blocked(r, "trusted approval missing")
        self.assertIn("'attacker' ignored", r.stdout)

    # -- pre-mortem ----------------------------------------------------------------------------------------
    def test_open_critical_blocks(self):
        self.premortem([finding(1, "critical", "open")])
        self.blocked(self.guard(reviews=[review("maintainer")]), "open CRITICAL finding #1")

    def test_open_high_blocks_even_with_approval(self):
        self.premortem([finding(1, "high", "open")])
        self.blocked(self.guard(reviews=[review("maintainer")]), "open HIGH finding #1")

    def test_resolved_findings_pass_without_needing_approval(self):
        self.premortem([finding(1, "critical", "resolved"), finding(2, "high", "resolved"), finding(3, "medium", "recorded")])
        self.ok(self.guard(reviews=[]))

    def test_user_disposition_needs_the_user_marker_and_trusted_approval(self):
        self.premortem([finding(1, "high", "dispositioned", by="user")])
        self.blocked(self.guard(reviews=[]), "trusted approval missing")
        self.ok(self.guard(reviews=[review("maintainer")]))
        self.premortem([finding(1, "high", "dispositioned")])  # the agent dispositioned it itself
        self.blocked(self.guard(reviews=[review("maintainer")]), "dispositioned without 'by: user'")

    def test_invalid_or_unreadable_premortem_blocks(self):
        (self.head / ".synora/quality/premortem-bad.json").write_text("{not json")
        self.blocked(self.guard(), "premortem-bad.json", "invalid")
        (self.head / ".synora/quality/premortem-bad.json").write_text(json.dumps({"schema": 1, "findings": [{"id": 1, "severity": "urgent", "status": "open"}]}))
        self.blocked(self.guard(), "invalid finding #1")

    def test_legacy_markdown_header_count_cannot_hide_open_findings(self):
        (self.head / ".synora/quality/premortem-old.md").write_text("# Pre-mortem\nOpen Critical/High: 2\n")
        self.blocked(self.guard(), "open HIGH")

    def test_incomplete_task_marker_blocks(self):
        (self.head / ".synora/quality/incomplete-t1.md").write_text("# Incomplete\nStatus: INCOMPLETE\n")
        self.blocked(self.guard(), "left incomplete")

    # -- required CI -------------------------------------------------------------------------------------------
    def test_failed_skipped_cancelled_missing_or_running_ci_blocks(self):
        for bad, needle in (
            (run("ui", conclusion="failure"), "failure"),
            (run("ui", conclusion="skipped"), "skipped"),
            (run("ui", conclusion="cancelled"), "cancelled"),
            (run("ui", conclusion="neutral"), "neutral"),
            (run("ui", status="in_progress", conclusion=None), "still in_progress"),
        ):
            with self.subTest(needle):
                self.blocked(self.guard(runs=[r for r in GREEN if r["name"] != "ui"] + [bad]), "required check 'ui' ", needle)
        self.blocked(self.guard(runs=[r for r in GREEN if r["name"] != "ui"]), "'ui' has not reported")

    def test_a_check_with_the_right_name_from_another_app_does_not_count(self):
        self.blocked(self.guard(runs=[r for r in GREEN if r["name"] != "ui"] + [run("ui", app="some-third-party")]), "'ui' has not reported")

    def test_latest_run_of_a_check_wins(self):
        runs = [r for r in GREEN if r["name"] != "ui"]
        self.ok(self.guard(runs=runs + [run("ui", conclusion="failure", started="2026-01-01T00:00:00Z"), run("ui", started="2026-01-01T01:00:00Z")]))
        self.blocked(self.guard(runs=runs + [run("ui", started="2026-01-01T00:00:00Z"), run("ui", conclusion="failure", started="2026-01-01T01:00:00Z")]), "failure")

    def test_missing_ci_data_or_no_required_checks_fail_closed(self):
        r = self.guard(runs=None)
        self.blocked(r, "check-run data unavailable")
        self.policy.write_text(json.dumps({"approvers": ["maintainer"], "requiredChecks": []}))
        self.blocked(self.guard(), "no required checks configured")

    def test_github_actions_without_a_token_fails_closed(self):
        r = self.guard(context=False, env={"GITHUB_ACTIONS": "true", "GITHUB_EVENT_PATH": "", "GITHUB_TOKEN": ""})
        self.blocked(r, "cannot read reviews or CI results")

    # -- full success ------------------------------------------------------------------------------------------
    def test_full_success(self):
        self.manual("APPROVED")
        self.premortem([finding(1, "high", "dispositioned", by="user"), finding(2, "critical", "resolved"), finding(3, "info", "recorded")])
        r = self.guard(reviews=[review("maintainer"), review("someone-else")])
        self.ok(r)
        self.assertIn("approved by 'maintainer'", r.stdout)
        self.assertIn("merge-guard: ok", r.stdout)

    # -- anti-tamper (compared with the base branch) ---------------------------------------------------------------
    def test_a_blocking_manual_test_on_base_cannot_be_deleted_or_downgraded(self):
        self.manual("PENDING", root=self.base)
        self.blocked(self.guard(base=True), "was removed by this change")
        self.manual("PENDING", required="no")
        self.blocked(self.guard(base=True), "was downgraded by this change")

    def test_an_open_premortem_on_base_cannot_be_deleted(self):
        self.premortem([finding(1, "high", "open")], root=self.base)
        self.blocked(self.guard(base=True), "removed by this change")
        self.premortem([finding(1, "high", "resolved")])
        self.ok(self.guard(base=True))  # replaced by a resolved record: fine


if __name__ == "__main__":
    unittest.main()
