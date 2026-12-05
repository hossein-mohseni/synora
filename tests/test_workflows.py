"""Static consistency of the GitHub-side configuration the merge guard depends on (text checks; no YAML dependency).

These prove the files agree with each other. They cannot prove GitHub has APPLIED the ruleset: that is a manual step.
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

GH = Path(__file__).resolve().parent.parent / ".github"


class Workflows(unittest.TestCase):
    def setUp(self):
        self.ci = (GH / "workflows/ci.yml").read_text(encoding="utf-8")
        self.guard = (GH / "workflows/merge-guard.yml").read_text(encoding="utf-8")
        self.policy = json.loads((GH / "synora-approvers.json").read_text(encoding="utf-8"))
        self.ruleset = json.loads((GH / "rulesets/main.json").read_text(encoding="utf-8"))

    def ci_check_names(self) -> set[str]:
        versions = re.findall(r'"(\d+\.\d+)"', re.search(r"python: \[(.*?)\]", self.ci).group(1))
        names = set()
        for n in re.findall(r"^    name: (.+)$", self.ci, re.M):  # job-level `name:` (steps are indented deeper)
            names |= {f"test ({v})" for v in versions} if "matrix.python" in n else {n.strip()}
        return names

    def test_guard_runs_on_push_and_when_a_review_is_submitted_or_dismissed(self):
        self.assertRegex(self.guard, r"pull_request:\n\s+types: \[opened, synchronize, reopened\]")
        self.assertRegex(self.guard, r"pull_request_review:\n\s+types: \[submitted, dismissed\]")

    def test_guard_token_is_read_only_and_policy_and_code_come_from_the_base_branch(self):
        self.assertRegex(self.guard, r"permissions:\n  contents: read\n  pull-requests: read\n  checks: read")
        self.assertNotRegex(self.guard, r"(?m)^\s+(contents|pull-requests|checks|statuses): write")
        self.assertIn("ref: ${{ github.event.pull_request.base.sha }}", self.guard)
        self.assertIn("base/synora/payload/claude/synora/guard.mjs", self.guard)
        self.assertIn("base/.github/synora-approvers.json", self.guard)
        self.assertIn("--base base --policy", self.guard)
        self.assertNotIn("pull_request_target", self.guard)  # never run PR-controlled code with a privileged token

    def test_guard_waits_for_ci_and_has_a_timeout(self):
        self.assertRegex(self.guard, r"--wait \d+")
        self.assertRegex(self.guard, r"timeout-minutes: \d+")

    def test_policy_required_checks_are_exactly_the_ci_jobs_and_never_the_guard_itself(self):
        self.assertEqual(set(self.policy["requiredChecks"]), self.ci_check_names())
        self.assertNotIn("merge-guard", self.policy["requiredChecks"])
        self.assertTrue(self.policy["approvers"])

    def test_ruleset_requires_review_last_push_approval_and_every_check(self):
        rules = {r["type"]: r.get("parameters", {}) for r in self.ruleset["rules"]}
        pr = rules["pull_request"]
        self.assertGreaterEqual(pr["required_approving_review_count"], 1)
        self.assertTrue(pr["dismiss_stale_reviews_on_push"])
        self.assertTrue(pr["require_code_owner_review"])
        self.assertTrue(pr["require_last_push_approval"])
        contexts = {c["context"] for c in rules["required_status_checks"]["required_status_checks"]}
        self.assertEqual(contexts, set(self.policy["requiredChecks"]) | {"merge-guard"})
        self.assertTrue(rules["required_status_checks"]["strict_required_status_checks_policy"])
        self.assertIn("non_fast_forward", rules)
        self.assertEqual(self.ruleset["bypass_actors"], [])
        self.assertEqual(self.ruleset["enforcement"], "active")  # the FILE says active; GitHub must still be told to apply it

    def test_enforcement_files_are_code_owned(self):
        owners = (GH / "CODEOWNERS").read_text(encoding="utf-8")
        for path in ("/.github/", "/.synora/", "/synora/payload/claude/synora/"):
            self.assertRegex(owners, rf"(?m)^{re.escape(path)}\s+@hossein-mohseni")
        for a in self.policy["approvers"]:
            self.assertIn(f"@{a}", owners)

    def test_ui_job_installs_agent_browser_and_nothing_else(self):
        ui = re.sub(r"(?m)^\s*#.*$", "", self.ci.split("  ui:")[1].split("\n  pre-commit:")[0])  # comments may name what is banned
        self.assertIn("npm install -g agent-browser", ui)
        self.assertNotRegex(ui.lower(), r"playwright|puppeteer|cypress|selenium")


if __name__ == "__main__":
    unittest.main()
