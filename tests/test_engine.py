"""Behavioural tests for the Claude Code hook engine. They run the REAL hook.mjs / task.mjs via node."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from synora.claude import write_claude_payload

NODE = shutil.which("node")
TRIVIAL = "fix typo in README"
MODERATE = "Add a --verbose flag to the bootstrap command and update the help text accordingly in the CLI module"
HANDOFF = (
    "Implement a complete architecture overhaul of the whole pipeline:\n"
    + "\n".join(f"{i}. step {i} touching the database schema and security of the ci/cd workflow" for i in range(1, 9))
)
PREVIEW = "\n".join(f"## {h}\nx" for h in [
    "Interpretation", "Refined prompt", "Investigation findings", "Plan", "Acceptance criteria",
    "Definition of Done", "Verification", "Assumptions & open questions"])


@unittest.skipUnless(NODE, "node is required for the hook engine")
class EngineCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        write_claude_payload(self.root)
        self.env = {**os.environ, "CLAUDE_PROJECT_DIR": str(self.root), "SYNORA_RTK": "0"}
        self.addCleanup(self.tmp.cleanup)

    # -- helpers ---------------------------------------------------------------------------
    def hook(self, event: str, payload: dict) -> dict:
        r = subprocess.run([NODE, str(self.root / ".claude/synora/hook.mjs"), event], input=json.dumps(payload),
                           capture_output=True, text=True, env=self.env, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout) if r.stdout.strip() else {}

    def task(self, *args: str, ok: bool = True) -> str:
        r = subprocess.run([NODE, str(self.root / ".claude/synora/task.mjs"), *args], capture_output=True, text=True,
                           env=self.env, cwd=self.root, timeout=120)
        if ok:
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        else:
            self.assertNotEqual(r.returncode, 0, f"expected failure: {r.stdout}")
        return r.stdout + r.stderr

    def prompt(self, text: str) -> str:
        out = self.hook("UserPromptSubmit", {"prompt": text})
        return out["hookSpecificOutput"]["additionalContext"]

    def decision(self, tool: str, tool_input: dict, **extra) -> str:
        out = self.hook("PreToolUse", {"tool_name": tool, "tool_input": tool_input, **extra})
        return out.get("hookSpecificOutput", {}).get("permissionDecision", "allow")

    def state(self) -> dict:
        return json.loads((self.root / ".claude/state/task.json").read_text())

    def edit(self, name="app.py"):
        self.hook("PostToolUse", {"tool_name": "Edit", "tool_input": {"file_path": str(self.root / name)}})

    def to_executing(self, text=MODERATE):
        self.prompt(text)
        self.task("advance", "refined") if self.state()["cls"]["complexity"] == "simple" else (
            self.task("advance", "investigating"), self.task("advance", "refined"))
        (self.root / "p.md").write_text(PREVIEW)
        self.task("advance", "previewed", "--preview", "p.md")
        self.task("advance", "executing")

    # -- classification / Grill Me policy ---------------------------------------------------
    def test_classification_and_grill_policy(self):
        self.prompt(TRIVIAL)
        self.assertEqual(self.state()["cls"]["complexity"], "trivial")
        self.assertFalse(self.state()["cls"]["grill"])
        self.prompt(MODERATE)
        self.assertFalse(self.state()["cls"]["grill"], "clear task must not be grilled")
        self.prompt(HANDOFF)
        cls = self.state()["cls"]
        self.assertEqual((cls["complexity"], cls["grill"], cls["investigate"]), ("complex", True, True))

    def test_reclassify_is_raise_only(self):
        self.prompt(HANDOFF)
        self.task("reclassify", "--complexity", "trivial")
        self.assertEqual(self.state()["cls"]["complexity"], "complex")

    # -- Prompt Master gate -----------------------------------------------------------------
    def test_edits_blocked_until_executing_and_light_only_for_trivial(self):
        self.prompt(MODERATE)
        self.assertEqual(self.decision("Edit", {"file_path": str(self.root / "a.py"), "new_string": "x"}), "deny")
        self.assertEqual(self.decision("Bash", {"command": "echo hi > out.txt"}), "deny")
        self.assertEqual(self.decision("Bash", {"command": "rg foo src"}), "allow")
        self.assertEqual(self.decision("Write", {"file_path": str(self.root / ".claude/state/preview-draft.md"), "content": "x"}), "allow")
        self.task("advance", "executing", "--light", ok=False)
        self.prompt(TRIVIAL)
        self.task("advance", "executing", "--light")
        self.assertEqual(self.decision("Edit", {"file_path": str(self.root / "a.py"), "new_string": "x"}), "allow")

    def test_preview_validation_and_grill_section(self):
        self.prompt(HANDOFF)
        self.task("advance", "refined", ok=False)  # must investigate first
        self.task("advance", "investigating")
        self.task("advance", "refined")
        (self.root / "bad.md").write_text("## Interpretation\nx")
        self.assertIn("missing sections", self.task("advance", "previewed", "--preview", "bad.md", ok=False))
        (self.root / "p.md").write_text(PREVIEW)
        self.assertIn("Grill", self.task("advance", "previewed", "--preview", "p.md", ok=False))
        (self.root / "p.md").write_text(PREVIEW + "\n## Grill\nnone needed: repo answers it")
        self.task("advance", "previewed", "--preview", "p.md")

    def test_open_question_blocks_execution_until_user_answers(self):
        self.prompt(MODERATE)
        self.task("advance", "refined")
        (self.root / "p.md").write_text(PREVIEW)
        self.task("advance", "previewed", "--preview", "p.md")
        self.task("ask", "Which output format?")
        self.task("advance", "executing", ok=False)
        reply = self.hook("UserPromptSubmit", {"prompt": "JSON please"})["hookSpecificOutput"]["additionalContext"]
        self.assertIn("answered", reply)
        self.assertEqual(self.state()["phase"], "previewed")  # continuation, not a new task
        self.task("advance", "executing")

    # -- evidence-based completion + pre-mortem ---------------------------------------------
    def test_completion_requires_fresh_evidence_and_premortem(self):
        self.to_executing()
        self.edit()
        self.task("advance", "validating")
        self.assertIn("no evidence", self.task("advance", "completed", ok=False))
        self.task("gate", "test", "--", "python", "-c", "print('ok')")
        self.assertIn("pre-mortem not finalized", self.task("advance", "completed", ok=False))
        self.task("premortem", "add", "--severity", "high", "--title", "data loss on retry")
        self.task("premortem", "finalize")
        self.assertIn("HIGH open", self.task("advance", "completed", ok=False))
        self.task("premortem", "resolve", "1", "--note", "idempotent retry added + test")
        self.task("premortem", "finalize")
        # evidence goes stale when files change afterwards
        self.edit("later.py")
        self.assertIn("stale", self.task("advance", "completed", ok=False))
        self.task("gate", "test", "--", "python", "-c", "print('ok')")
        self.assertIn("phase=completed", self.task("advance", "completed"))
        self.assertTrue(list((self.root / ".synora/quality").glob("premortem-*.md")))

    def test_failed_gate_blocks_completion_and_disposition_needs_user(self):
        self.to_executing()
        self.edit()
        self.task("advance", "validating")
        self.task("gate", "test", "--", "python", "-c", "import sys; sys.exit(3)", ok=False)
        self.assertIn("FAILED", self.task("advance", "completed", ok=False))
        self.task("premortem", "add", "--severity", "critical", "--title", "x")
        self.task("premortem", "disposition", "1", "--note", "agent says fine", ok=False)  # needs --by user
        self.assertEqual(self.decision("Bash", {"command": 'node task.mjs premortem disposition 1 --by user --note "ok"'}), "ask")
        self.assertEqual(self.decision("Bash", {"command": "node task.mjs waive test --reason r"}), "ask")

    def test_docs_only_change_needs_no_gates(self):
        self.to_executing()
        self.hook("PostToolUse", {"tool_name": "Edit", "tool_input": {"file_path": str(self.root / "README.md")}})
        self.assertIn("no gates required", self.task("gates"))

    def test_stop_hook_blocks_incomplete_then_reports(self):
        self.to_executing()
        self.edit()
        self.assertEqual(self.hook("Stop", {}).get("decision"), "block")
        self.assertEqual(self.hook("Stop", {}).get("decision"), "block")
        self.assertIn("INCOMPLETE", self.hook("Stop", {}).get("systemMessage", ""))  # no infinite loop

    def test_stop_allows_when_nothing_changed_or_awaiting_user(self):
        self.prompt(MODERATE)
        self.assertEqual(self.hook("Stop", {}), {})
        self.task("ask", "q?")
        self.assertEqual(self.hook("Stop", {}), {})

    # -- UI testing policy ------------------------------------------------------------------
    def test_legacy_browser_frameworks_denied_agent_browser_allowed(self):
        for cmd in ("npx playwright test", "npm i -D playwright", "pip install selenium", "uvx playwright install", "cypress run"):
            self.assertEqual(self.decision("Bash", {"command": cmd}), "deny", cmd)
        for cmd in ("agent-browser open http://localhost:3000", "rg playwright docs", "git log --oneline"):
            self.assertEqual(self.decision("Bash", {"command": cmd}), "allow", cmd)
        pkg = str(self.root / "package.json")
        self.assertEqual(self.decision("Write", {"file_path": pkg, "content": '{"devDependencies":{"@playwright/test":"1"}}'}), "deny")
        self.assertEqual(self.decision("Write", {"file_path": str(self.root / "new_test.py"), "content": "from playwright.sync_api import x"}), "deny")

    def test_ui_gate_requires_agent_browser_and_fresh_screenshot(self):
        self.to_executing("Update the page layout and button css for the dashboard component in the browser ui")
        self.assertTrue(self.state()["cls"]["ui"])
        shot = self.root / "screenshots" / "ui-check.png"
        script = self.root / "ui_script.py"
        script.write_text(f"import pathlib\npathlib.Path(r'{shot}').parent.mkdir(exist_ok=True)\npathlib.Path(r'{shot}').write_bytes(b'png')\n")
        self.task("gate", "ui", "--", "python", "ui_script.py", ok=False)  # does not reference agent-browser
        script.write_text(script.read_text() + "# drives agent-browser open/snapshot\n")
        self.task("gate", "ui", "--", "python", "ui_script.py")
        shot.unlink()
        self.task("gate", "ui", "--", "python", "-c", "pass  # agent-browser", ok=False)  # no screenshot written

    def test_legacy_browser_opt_in_is_explicit_config(self):
        cfg = self.root / ".claude/synora.config.json"
        cfg.write_text(json.dumps({**json.loads(cfg.read_text()), "legacyBrowserFrameworks": True}))
        self.assertEqual(self.decision("Bash", {"command": "npx playwright test"}), "allow")

    # -- model routing + subagent policy ---------------------------------------------------
    def test_model_routing_guard(self):
        self.hook("SessionStart", {"model": "claude-opus-5-5"})
        agent = lambda **ti: self.decision("Agent", ti)
        self.assertEqual(agent(subagent_type="synora-implementer", model="opus"), "deny")
        self.assertEqual(agent(subagent_type="synora-architect", model="opus"), "allow")
        self.assertEqual(agent(subagent_type="general-purpose"), "deny")  # would inherit Opus
        self.assertEqual(agent(subagent_type="general-purpose", model="sonnet"), "allow")
        self.assertEqual(agent(subagent_type="synora-implementer"), "allow")
        self.assertEqual(agent(subagent_type="Explore"), "allow")

    def test_session_start_warns_when_not_opus(self):
        msg = self.hook("SessionStart", {"model": "claude-sonnet-5"})["hookSpecificOutput"]["additionalContext"]
        self.assertIn("WARNING", msg)
        msg = self.hook("SessionStart", {"model": "claude-opus-5-5"})["hookSpecificOutput"]["additionalContext"]
        self.assertNotIn("WARNING", msg)

    def test_every_subagent_gets_policy_digest_and_must_report_evidence(self):
        digest = self.hook("SubagentStart", {"agent_type": "Explore"})["hookSpecificOutput"]["additionalContext"]
        for needle in ("Evidence", "agent-browser", "caveman ultra", "ponytail ultra", "ESCALATE", "never claim a test passed"):
            self.assertIn(needle, digest)
        stop = lambda **kw: self.hook("SubagentStop", {"agent_type": "synora-implementer", **kw})
        self.assertEqual(stop(last_assistant_message="done").get("decision"), "block")
        self.assertEqual(stop(last_assistant_message="done\nEvidence: unittest -> 3 passed"), {})
        self.assertEqual(stop(last_assistant_message="done", stop_hook_active=True), {})
        self.assertEqual(self.hook("SubagentStop", {"agent_type": "synora-architect", "last_assistant_message": "x"}), {})

    # -- destructive / remote operations ---------------------------------------------------
    def test_destructive_and_remote_actions_need_approval(self):
        for cmd in ("git push origin main", "rm -rf build", "git reset --hard HEAD~1", "gh pr merge 3",
                    "gh api -X PUT repos/o/r/branches/main/protection", "psql -c 'DROP TABLE users;'"):
            self.assertEqual(self.decision("Bash", {"command": cmd}), "ask", cmd)
        self.assertEqual(self.decision("Bash", {"command": "gh pr merge 3 --admin"}), "deny")
        self.assertEqual(self.decision("Bash", {"command": "git status"}), "allow")

    def test_github_account_guard(self):
        cfg = self.root / ".claude/synora.config.json"
        cfg.write_text(json.dumps({**json.loads(cfg.read_text()), "requiredGithubAccount": "definitely-not-this-account-xyz"}))
        out = self.hook("PreToolUse", {"tool_name": "Bash", "tool_input": {"command": "git push origin feat"}})
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertIn("GitHub account guard", out["hookSpecificOutput"]["permissionDecisionReason"])

    @unittest.skipUnless(shutil.which("rtk"), "rtk not installed")
    def test_rtk_rewrites_noisy_commands(self):
        self.env.pop("SYNORA_RTK")
        out = self.hook("PreToolUse", {"tool_name": "Bash", "tool_input": {"command": "git status"}})
        self.assertTrue(out["hookSpecificOutput"]["updatedInput"]["command"].startswith("rtk "))
        self.env["SYNORA_RTK"] = "0"
        self.assertEqual(self.hook("PreToolUse", {"tool_name": "Bash", "tool_input": {"command": "git status"}}), {})

    # -- manual tests + scheduler -----------------------------------------------------------
    def test_manual_test_document_is_pending_and_reported(self):
        self.prompt(MODERATE)
        out = self.task("manual-test", "--title", "iOS Safari checkout", "--env", "iPhone 15 / iOS 19", "--step", "Open cart",
                        "--step", "Pay", "--expect", "Receipt shown", "--prereq", "Test card")
        doc = self.root / ".synora/manual-tests/ios-safari-checkout.md"
        text = doc.read_text()
        for needle in ("Status: PENDING", "Required for merge: yes", "iPhone 15", "1. Open cart", "2. Pay", "Receipt shown"):
            self.assertIn(needle, text)
        self.assertIn("manual tests pending: 1", self.task("report"))
        self.assertIn("not a pass", out)

    def test_scheduler_is_dynamic_conflict_aware_and_routes_models(self):
        def sched(streams, **kw):
            f = self.root / "w.json"
            f.write_text(json.dumps({"workstreams": streams, **kw}))
            return self.task("schedule", "w.json")
        five = [{"id": f"s{i}", "kind": "implement", "files": [f"f{i}.py"], "est": "S"} for i in range(5)]
        self.assertIn("parallel x5", sched(five))
        clash = [{"id": "a", "kind": "implement", "files": ["x.py"]}, {"id": "b", "kind": "refactor", "files": ["x.py"]}]
        out = sched(clash)
        self.assertIn("wave 2", out)
        self.assertIn("shares x.py", out)
        chain = [{"id": "d", "kind": "architecture"}, {"id": "i", "kind": "implement", "deps": ["d"]}, {"id": "t", "kind": "typo", "deps": ["i"]}]
        out = sched(chain)
        self.assertIn("d[opus]", out); self.assertIn("i[sonnet]", out); self.assertIn("t[haiku]", out)
        self.assertIn("wave 3", out)
        self.assertIn("parallel x1", out)
        self.assertIn("wave 2", sched(five, budgetTokens=20000))  # budget splits a wave
        f = self.root / "c.json"
        f.write_text(json.dumps({"workstreams": [{"id": "a", "kind": "implement", "deps": ["b"]}, {"id": "b", "kind": "implement", "deps": ["a"]}]}))
        self.assertIn("cycle", self.task("schedule", "c.json", ok=False))


if __name__ == "__main__":
    unittest.main()
