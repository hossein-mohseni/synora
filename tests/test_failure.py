"""Failure policy: critical enforcement fails CLOSED with a recovery path; diagnostics fail open; overrides are explicit."""
from __future__ import annotations

import json

from tests.helpers import MODERATE, HookCase


class FailurePolicy(HookCase):
    def corrupt_engine(self, name: str = "lib/classify.mjs") -> None:
        (self.root / ".claude/synora" / name).write_text("export const x = ;  // syntax error\n")

    def decision_of(self, r) -> str:
        out = json.loads(r.stdout) if r.stdout.strip() else {}
        return out.get("hookSpecificOutput", {}).get("permissionDecision", "allow")

    # -- engine cannot even load ---------------------------------------------------------------
    def test_broken_engine_denies_tools_and_blocks_stop_instead_of_silently_allowing(self):
        self.corrupt_engine()
        r = self.raw_hook("PreToolUse", {"tool_name": "Edit", "tool_input": {"file_path": str(self.root / "a.py")}})
        self.assertEqual(r.returncode, 0)
        self.assertEqual(self.decision_of(r), "deny")
        self.assertIn("fail-closed", r.stdout)
        self.assertIn("SYNORA_HOOK_FAILURE=allow", r.stdout)  # actionable recovery
        stop = json.loads(self.raw_hook("Stop", {}).stdout)
        self.assertEqual(stop["decision"], "block")
        again = json.loads(self.raw_hook("Stop", {"stop_hook_active": True}).stdout)
        self.assertNotIn("decision", again)  # never an endless stop loop
        self.assertIn("could NOT be verified", again["systemMessage"])
        self.assertIn("DEGRADED", self.raw_hook("UserPromptSubmit", {"prompt": "fix it"}).stdout)
        self.assertIn("failed to load", (self.state_dir() / "hook-errors.log").read_text())

    def test_broken_engine_fails_open_only_for_non_critical_events(self):
        self.corrupt_engine()
        for event in ("SessionStart", "PostToolUse", "SubagentStart", "SubagentStop"):
            r = self.raw_hook(event, {"tool_name": "Edit", "tool_input": {}})
            self.assertEqual(r.returncode, 0, event)
            self.assertEqual(r.stdout.strip(), "", event)

    def test_user_env_var_is_the_explicit_opt_out_for_a_broken_engine(self):
        self.corrupt_engine()
        r = self.raw_hook("PreToolUse", {"tool_name": "Edit", "tool_input": {"file_path": "a.py"}}, env={"SYNORA_HOOK_FAILURE": "allow"})
        self.assertEqual(self.decision_of(r), "allow")

    # -- engine loads but state is unreadable ----------------------------------------------------
    def corrupt_state(self):
        self.prompt(MODERATE)
        tid = self.task_id()
        (self.state_dir() / "tasks" / tid / "task.json").write_text("{not json")
        return tid

    def test_corrupt_task_state_fails_closed_for_critical_events(self):
        self.corrupt_state()
        self.assertEqual(self.decision("Edit", {"file_path": str(self.root / "a.py")}), "deny")
        self.assertEqual(self.decision("Bash", {"command": "touch x"}), "deny")
        stop = self.hook("Stop", {})
        self.assertEqual(stop.get("decision"), "block")
        self.assertIn("task.mjs", stop["reason"])  # recovery path named
        self.assertIn("corrupt", (self.state_dir() / "hook-errors.log").read_text())
        self.assertIn("corrupt", self.task("doctor", ok=False))

    def test_failed_classification_blocks_mutation_until_it_recovers(self):
        (self.root / ".claude/state").mkdir(parents=True)
        (self.root / ".claude/state/sessions").write_text("not a directory")  # makes task creation fail
        ctx = self.prompt("fix the bug in app.py")
        self.assertIn("ENFORCEMENT DEGRADED", ctx)
        self.assertEqual(self.decision("Edit", {"file_path": str(self.root / "app.py")}), "deny")
        self.assertEqual(self.decision("Bash", {"command": "echo hi > app.py"}), "deny")
        self.assertEqual(self.decision("Bash", {"command": "git status"}), "allow")  # read-only stays usable

    # -- overrides are explicit, task-scoped, audited and user-initiated -----------------------------
    def test_override_is_task_scoped_audited_and_requires_the_user(self):
        self.prompt(MODERATE)
        a = self.task_id()
        cmd = 'node .claude/synora/task.mjs override --reason "hook bug"'
        self.assertEqual(self.decision("Bash", {"command": cmd}), "deny")  # agent cannot grant itself one before executing
        out = self.task("override", "--reason", "user: hook crash under investigation")
        self.assertIn("this task only", out)
        t = self.state()
        self.assertEqual(t["overrides"][0]["kind"], "hook-failure")
        self.assertEqual(t["overrides"][0]["by"], "user-authorised")
        self.assertIn("override: hook-failure (user: hook crash under investigation)", self.task("report"))
        # a different task has no override
        self.prompt("Add input validation to the export command in the CLI module and cover it with tests", sid="other")
        self.assertEqual(self.state("other")["overrides"], [])
        self.assertEqual(a, self.task_id())

    def test_override_requires_a_reason_and_an_asked_user_when_executing(self):
        self.to_executing(MODERATE)
        self.assertIn("--reason", self.task("override", ok=False))
        cmd = 'node .claude/synora/task.mjs override --reason "x"'
        self.assertEqual(self.decision("Bash", {"command": cmd}), "ask")  # the user approves it, not the agent
        self.assertEqual(self.decision("Bash", {"command": 'node .claude/synora/task.mjs waive ui --reason "x"'}), "ask")


if __name__ == "__main__":
    import unittest

    unittest.main()
