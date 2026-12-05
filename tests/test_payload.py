"""Payload packaging, Headroom removal, shared-policy propagation and settings merge."""
from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from synora import claude, mcp, templates
from synora.claude import HOOK_EVENTS, PAYLOAD_ROOT, check_claude_payload, merge_settings, write_claude_payload
from synora.tools import install_tools
from synora.workspace import discover_workspace

REPO = Path(__file__).resolve().parents[1]
EXPECTED_MODELS = {
    "synora-architect": "opus", "synora-reviewer": "opus",
    "synora-implementer": "sonnet", "synora-investigator": "sonnet", "synora-ui-tester": "sonnet",
    "synora-mechanic": "haiku",
}


class HeadroomRemoved(unittest.TestCase):
    def test_no_headroom_in_generated_policy_or_mcp(self):
        blob = templates.agents_block(["."]) + templates.pointer_block() + templates.claude_pointer_block()
        blob += "".join(body for body, _ in templates.RULES.values())
        self.assertNotIn("headroom", blob.lower())
        self.assertNotIn("headroom", mcp.MCP_SERVER_NAMES)
        self.assertNotIn("headroom", mcp.build_mcp_servers(REPO))

    def test_install_plan_has_no_headroom(self):
        versions = install_tools(discover_workspace(REPO), dry_run=True)
        self.assertEqual(set(versions), {"codebase-memory-mcp", "graphify", "semble", "rtk", "agent-browser"})

    def test_retired_entry_pruned_but_user_servers_kept(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "mcp.json"
            p.write_text(json.dumps({"mcpServers": {
                "headroom": {"command": "headroom", "args": ["mcp", "serve"]},
                "mine": {"command": "my-tool"},
                "headroom-lookalike": {"command": "x"}}}))
            mcp.merge_mcp_json(p, REPO)
            names = set(json.loads(p.read_text())["mcpServers"])
            self.assertNotIn("headroom", names)
            self.assertTrue({"mine", "headroom-lookalike"} <= names)

    def test_repo_tracked_files_have_no_stale_headroom_refs(self):
        # Intentional exceptions: historical changelog entries, the retired-entry pruner, this test.
        allowed = {"CHANGELOG.md", "CHANGELOG.fa.md", "CHANGELOG.ar.md", "CHANGELOG.zh.md", "synora/mcp.py", "tests/test_payload.py"}
        git = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=REPO, capture_output=True, text=True)
        if git.returncode != 0:
            self.skipTest("not a git checkout")
        hits = [rel for rel in git.stdout.split() if rel not in allowed and not rel.endswith((".png", ".lock"))
                and "headroom" in (REPO / rel).read_text(encoding="utf-8", errors="ignore").lower()]
        self.assertEqual(hits, [], "stale Headroom references")


class PayloadCase(unittest.TestCase):
    def test_write_then_validate_clean(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write_claude_payload(root)
            bad = [(i, detail) for i, ok, detail in check_claude_payload(root) if not ok]
            self.assertEqual(bad, [])
            self.assertIn(".claude/state/", (root / ".gitignore").read_text())

    def test_drift_is_detected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write_claude_payload(root)
            (root / ".claude/rules/synora-engineering.md").write_text("tampered")
            failed = {i for i, ok, _ in check_claude_payload(root) if not ok}
            self.assertIn("claude:payload", failed)

    def test_settings_merge_keeps_foreign_hooks_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / ".claude" / "settings.json"
            p.parent.mkdir()
            foreign = {"matcher": "Bash", "hooks": [{"type": "command", "command": "my-linter"}]}
            p.write_text(json.dumps({"model": "opus", "permissions": {"deny": ["Read(.env)"]}, "hooks": {"PreToolUse": [foreign]}}))
            merge_settings(p)
            first = p.read_text()
            merge_settings(p)
            self.assertEqual(p.read_text(), first)
            data = json.loads(first)
            self.assertEqual(data["model"], "opus")
            self.assertEqual(data["permissions"], {"deny": ["Read(.env)"]})
            self.assertIn(foreign, data["hooks"]["PreToolUse"])
            self.assertEqual(set(data["hooks"]) , set(HOOK_EVENTS))
            self.assertEqual(sum(claude._is_synora_entry(e) for e in data["hooks"]["PreToolUse"]), 1)

    def test_user_owned_config_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write_claude_payload(root)
            cfg = root / ".claude/synora.config.json"
            cfg.write_text('{"gates": {"test": "make test"}}')
            write_claude_payload(root)
            self.assertEqual(json.loads(cfg.read_text())["gates"], {"test": "make test"})

    def test_model_routing_is_explicit_per_agent(self):
        found = {}
        for f in (PAYLOAD_ROOT / "agents").glob("*.md"):
            fm = claude._frontmatter(f.read_text(encoding="utf-8"))
            found[fm["name"].strip()] = fm["model"].strip()
        self.assertEqual(found, EXPECTED_MODELS)

    def test_read_only_roles_cannot_edit(self):
        for name in ("synora-architect", "synora-reviewer", "synora-investigator", "synora-ui-tester"):
            text = (PAYLOAD_ROOT / "agents" / f"{name}.md").read_text(encoding="utf-8")
            self.assertRegex(text, r"disallowedTools:.*Edit", name)

    def test_shared_policy_covers_every_role_and_both_styles(self):
        eng = (PAYLOAD_ROOT / "rules/synora-engineering.md").read_text(encoding="utf-8")
        for needle in ("Caveman ultra", "Ponytail ultra", "Evidence, not assumptions", "Escalate", "unrelated refactors"):
            self.assertIn(needle, eng)
        hook = (PAYLOAD_ROOT / "synora/hook-main.mjs").read_text(encoding="utf-8")
        self.assertIn("SubagentStart", hook)  # digest reaches built-in Explore/Plan, which skip CLAUDE.md + rules
        for agent in (PAYLOAD_ROOT / "agents").glob("*.md"):
            self.assertIn("Evidence", agent.read_text(encoding="utf-8"), agent.name)

    def test_ui_testing_policy_is_agent_browser_everywhere(self):
        for rel in ("rules/synora-ui-testing.md", "skills/synora-ui-test/SKILL.md", "agents/synora-ui-tester.md"):
            text = (PAYLOAD_ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("agent-browser", text, rel)
            self.assertRegex(text, r"(?i)never playwright|not playwright", rel)
        self.assertIn("browser.md", templates.RULES)
        self.assertIn("vercel-labs/agent-browser", (PAYLOAD_ROOT / "rules/synora-ui-testing.md").read_text(encoding="utf-8"))

    def test_skills_have_valid_frontmatter(self):
        names = set()
        for f in (PAYLOAD_ROOT / "skills").glob("*/SKILL.md"):
            fm = claude._frontmatter(f.read_text(encoding="utf-8"))
            self.assertEqual(fm["name"].strip(), f.parent.name)
            self.assertTrue(fm["description"].strip())
            names.add(fm["name"].strip())
        self.assertEqual(names, {"synora-prompt-master", "synora-grill", "synora-premortem", "synora-ui-test", "synora-manual-test"})

    def test_always_loaded_rules_stay_small(self):
        # token budget guard: unconditional rules load in every session and every subagent
        total = sum(len(f.read_text(encoding="utf-8")) for f in (PAYLOAD_ROOT / "rules").glob("*.md")
                    if "paths:" not in f.read_text(encoding="utf-8"))
        self.assertLess(total, 9000, f"always-loaded rules are {total} chars; trim them")

    def test_claude_pointer_does_not_double_load_agents_md(self):
        self.assertNotRegex(templates.claude_pointer_block(), r"(?m)^@")
        self.assertIn(".claude/rules", templates.claude_pointer_block())


class ConditionalContext(unittest.TestCase):
    def test_context_tools_are_conditional_not_a_pipeline(self):
        agents = templates.agents_block(["."])
        self.assertNotIn("Pipeline Order", agents)
        self.assertNotRegex(agents, r"\[\d\. [A-Z-]+\]")  # the old numbered always-on stage chain
        self.assertIn("on demand", agents)
        self.assertIn("Grill-me: ONLY for complex", agents)
        for rule in ("source.md", "grill.md"):
            self.assertRegex(templates.RULES[rule][0], r"(?i)on demand|complex only")
        self.assertRegex((PAYLOAD_ROOT / "rules/synora-context.md").read_text(encoding="utf-8"), r"(?i)on demand")

    def test_policy_text_mentions_all_lifecycle_phases(self):
        phases = ["received", "classified", "investigating", "refined", "previewed", "executing", "validating", "completed"]
        for text in (templates.agents_block(["."]), templates.RULES["prompt-master.md"][0], (PAYLOAD_ROOT / "rules/synora-workflow.md").read_text(encoding="utf-8")):
            for p in phases:
                self.assertRegex(text, rf"(?i){p}")


if __name__ == "__main__":
    unittest.main()
