"""Shared harness: runs the REAL hook.mjs / task.mjs / guard.mjs via node inside a temp project."""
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
GIT = shutil.which("git")
TRIVIAL = "fix typo in README"
MODERATE = "Add a --verbose flag to the bootstrap command and update the help text accordingly in the CLI module"
HANDOFF = (
    "Implement a complete architecture overhaul of the whole pipeline:\n"
    + "\n".join(f"{i}. step {i} touching the database schema and security of the ci/cd workflow" for i in range(1, 9))
)
UI_TASK = "Update the page layout and button css for the dashboard component in the browser ui"
PREVIEW = "\n".join(f"## {h}\nx" for h in [
    "Interpretation", "Refined prompt", "Investigation findings", "Plan", "Acceptance criteria",
    "Definition of Done", "Verification", "Assumptions & open questions"])
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}


LIB = Path(__file__).resolve().parents[1] / "synora" / "payload" / "claude" / "synora" / "lib"


def js(code: str):
    """Evaluate an ES module snippet against the payload's lib/ (`__LIB__` = its file URL); returns parsed stdout JSON."""
    r = subprocess.run([NODE, "--input-type=module"], input=code.replace("__LIB__", LIB.as_uri()), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@unittest.skipUnless(NODE, "node is required for the hook engine")
class HookCase(unittest.TestCase):
    use_git = False

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("SYNORA_")}
        self.env.update(CLAUDE_PROJECT_DIR=str(self.root), SYNORA_RTK="0", **GIT_ENV)
        if self.use_git:
            if not GIT:
                self.skipTest("git is required")
            self.git("init", "-q")
            (self.root / "app.py").write_text("print('v1')\n")
            (self.root / "README.md").write_text("# demo\n")
        write_claude_payload(self.root)
        if self.use_git:
            (self.root / ".gitignore").write_text(".claude/state/\n__pycache__/\n")
            self.git("add", "-A")
            self.git("commit", "-q", "-m", "init")

    # -- subprocess helpers ----------------------------------------------------------------
    def git(self, *args: str) -> str:
        r = subprocess.run(["git", *args], cwd=self.root, capture_output=True, text=True, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def raw_hook(self, event: str, payload: dict, sid: str | None = None, env: dict | None = None) -> subprocess.CompletedProcess:
        if sid:
            payload = {**payload, "session_id": sid}
        return subprocess.run([NODE, str(self.root / ".claude/synora/hook.mjs"), event], input=json.dumps(payload),
                              capture_output=True, text=True, env={**self.env, **(env or {})}, timeout=90)

    def hook(self, event: str, payload: dict, sid: str | None = None) -> dict:
        r = self.raw_hook(event, payload, sid)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout) if r.stdout.strip() else {}

    def task(self, *args: str, ok: bool = True, task_id: str | None = None, env: dict | None = None, cwd: Path | None = None) -> str:
        pre = ["--task", task_id] if task_id else []
        r = subprocess.run([NODE, str(self.root / ".claude/synora/task.mjs"), *pre, *args], capture_output=True, text=True,
                           env={**self.env, **(env or {})}, cwd=cwd or self.root, timeout=180)
        if ok:
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        else:
            self.assertNotEqual(r.returncode, 0, f"expected failure: {r.stdout}")
        return r.stdout + r.stderr

    def prompt(self, text: str, sid: str | None = None, **extra) -> str:
        out = self.hook("UserPromptSubmit", {"prompt": text, **extra}, sid)
        return out["hookSpecificOutput"]["additionalContext"]

    def decision(self, tool: str, tool_input: dict, sid: str | None = None, **extra) -> str:
        out = self.hook("PreToolUse", {"tool_name": tool, "tool_input": tool_input, **extra}, sid)
        return out.get("hookSpecificOutput", {}).get("permissionDecision", "allow")

    # -- state accessors -------------------------------------------------------------------
    def state_dir(self) -> Path:
        return self.root / ".claude/state"

    def task_id(self, sid: str = "default") -> str:
        return json.loads((self.state_dir() / "sessions" / f"{sid}.json").read_text())["taskId"]

    def state(self, sid: str = "default") -> dict:
        return json.loads((self.state_dir() / "tasks" / self.task_id(sid) / "task.json").read_text())

    def evidence(self, task_id: str | None = None, sid: str = "default") -> list[dict]:
        p = self.state_dir() / "tasks" / (task_id or self.task_id(sid)) / "evidence.jsonl"
        return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []

    # -- workflow helpers ------------------------------------------------------------------
    def edit(self, name: str = "app.py", content: str | None = None, sid: str | None = None) -> None:
        """Edit through the Edit tool (writes the file, then fires PostToolUse like Claude Code does)."""
        if content is not None:
            (self.root / name).write_text(content)
        self.hook("PostToolUse", {"tool_name": "Edit", "tool_input": {"file_path": str(self.root / name)}}, sid)

    def to_executing(self, text: str = MODERATE, sid: str | None = None) -> None:
        self.prompt(text, sid)
        cls = self.state(sid or "default")["cls"]
        tid = self.task_id(sid or "default")
        if cls["complexity"] == "simple":
            self.task("advance", "refined", task_id=tid)
        else:
            self.task("advance", "investigating", task_id=tid)
            self.task("advance", "refined", task_id=tid)
        draft = self.state_dir() / "preview-draft.md"  # where the protocol tells the agent to write it
        draft.write_text(PREVIEW + ("\n## Grill\nnone needed: repo answers it" if cls["grill"] else ""))
        self.task("advance", "previewed", "--preview", ".claude/state/preview-draft.md", task_id=tid)
        self.task("advance", "executing", task_id=tid)

    def configure(self, **cfg) -> None:
        p = self.root / ".claude/synora.config.json"
        p.write_text(json.dumps({**json.loads(p.read_text()), **cfg}))

    def gates(self, **gates: str) -> None:
        self.configure(gates=gates)

    def shell(self, command: str) -> None:
        """Run a command the way the Bash tool would (outside any Claude Code tool event)."""
        r = subprocess.run(command, shell=True, cwd=self.root, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def finish_premortem(self, task_id: str | None = None) -> None:
        self.task("premortem", "add", "--severity", "info", "--title", "reviewed: no blocking risk", task_id=task_id)
        self.task("premortem", "finalize", task_id=task_id)
