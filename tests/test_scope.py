"""Selecting an agent installs ONLY that agent's files — never another agent's (fake HOME, never real)."""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from synora import picker
from synora.agents import write_agent_files, write_global_pointers
from synora.detect import ACLI_REGISTRY, AgentInfo
from synora.mcp import register_mcp
from synora.scaffold import scaffold
from synora.skills import verify_skills
from synora.workspace import discover_workspace

# Independent of synora.surfaces on purpose: what each host is allowed to receive.
ALLOWED = {
    "cursor": (".cursor/",),
    "claude-code": ("CLAUDE.md", ".claude/", ".mcp.json", ".gitignore"),
    "codex": ("AGENTS.md", "~/.codex/"),
    "gemini": ("GEMINI.md", ".gemini/"),
    "copilot": (".github/copilot-instructions.md", ".vscode/mcp.json"),
    "antigravity": ("AGENTS.md", ".ai-stack/mcp.antigravity.json"),
    "windsurf": (".windsurf/rules/", "~/.codeium/"),
    "cline": (".clinerules",),
}
PRIMARY = {
    "cursor": ".cursor/rules/prompt-master.mdc", "claude-code": "CLAUDE.md", "codex": "AGENTS.md",
    "gemini": "GEMINI.md", "copilot": ".github/copilot-instructions.md", "antigravity": "AGENTS.md",
    "windsurf": ".windsurf/rules/prompt-master.md", "cline": ".clinerules",
}


class ScopeCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.root, self.home = base / "proj", base / "home"
        self.root.mkdir()
        self.home.mkdir()
        env = mock.patch.dict(os.environ, {"HOME": str(self.home), "USERPROFILE": str(self.home)})
        env.start()
        self.addCleanup(env.stop)
        self.addCleanup(self._tmp.cleanup)
        self.ws = discover_workspace(self.root)

    def _files(self) -> set[str]:
        out = {p.relative_to(self.root).as_posix() for p in self.root.rglob("*") if p.is_file()}
        return out | {"~/" + p.relative_to(self.home).as_posix() for p in self.home.rglob("*") if p.is_file()}

    def _install(self, ids):
        write_agent_files(self.root, self.ws, ids)
        register_mcp(self.root, ids)

    def test_every_agent_only_writes_its_own_files(self):
        for aid in ACLI_REGISTRY:
            with self.subTest(agent=aid):
                for d in (self.root, self.home):
                    for p in sorted(d.rglob("*"), reverse=True):
                        p.unlink() if p.is_file() else p.rmdir()
                self._install([aid])
                files = self._files()
                stray = [f for f in files if not f.startswith(ALLOWED[aid])]
                self.assertEqual(stray, [], f"{aid} wrote files belonging to other agents")
                self.assertIn(PRIMARY[aid], files)

    def test_cursor_leaves_every_other_agent_alone(self):
        self._install(["cursor"])
        files = self._files()
        for other in ("AGENTS.md", "CLAUDE.md", "GEMINI.md", ".clinerules", ".windsurf", ".claude", ".github",
                      ".vscode", ".gemini", ".mcp.json", "~/.codex", "~/.gemini", "~/.claude", "~/.cursor"):
            self.assertFalse([f for f in files if f == other or f.startswith(other + "/")], other)
        self.assertIn(".cursor/mcp.json", files)

    def test_no_selection_writes_nothing(self):
        self.assertEqual(write_agent_files(self.root, self.ws, []), [])
        self.assertEqual(register_mcp(self.root, []), [])
        self.assertEqual(self._files(), set())

    def test_shared_agents_md_has_one_block(self):
        self._install(["codex", "antigravity"])
        text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertEqual(text.count("# >>> AI-STACK v4 (managed) >>>"), 1)

    def test_scaffold_creates_no_agent_dirs(self):
        scaffold(self.root)
        for d in (".cursor", ".windsurf", ".github", ".claude", ".vscode"):
            self.assertFalse((self.root / d).exists(), d)

    def test_verify_checks_only_selected(self):
        self._install(["cursor"])
        results = verify_skills(self.root, ["cursor"])
        self.assertTrue(results and all(ok for _i, ok, _d in results), [d for _i, ok, d in results if not ok])
        self.assertFalse(any("AGENTS.md" in d or "CLAUDE" in d for _i, _o, d in results))
        (self.root / ".cursor/rules/ponytail.mdc").unlink()
        self.assertFalse(all(ok for _i, ok, _d in verify_skills(self.root, ["cursor"])))

    def test_foreign_mcp_servers_survive(self):
        cfg = self.root / ".cursor" / "mcp.json"
        cfg.parent.mkdir()
        cfg.write_text('{"mcpServers": {"mine": {"command": "x"}}}', encoding="utf-8")
        register_mcp(self.root, ["cursor"])
        self.assertIn('"mine"', cfg.read_text(encoding="utf-8"))

    def test_global_pointers_selected_only(self):
        paths = write_global_pointers(["codex"])
        self.assertEqual([p.relative_to(self.home).as_posix() for p in paths], [".codex/AGENTS.md"])
        self.assertEqual(self._files(), {"~/.codex/AGENTS.md"})

    def test_agents_flag(self):
        det = [AgentInfo(id="cursor", label="Cursor")]
        self.assertEqual(picker._parse_agents_flag("cursor,bogus", det), ["cursor"])
        self.assertEqual(picker._parse_agents_flag("gemini", det), ["gemini"])  # undetected id still allowed
        self.assertEqual(picker._parse_agents_flag("all", det), ["cursor"])


if __name__ == "__main__":
    unittest.main()
