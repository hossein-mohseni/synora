"""Mutation gate: shell commands are parsed and allow-listed per segment. No substring ever exempts a command."""
from __future__ import annotations

import json
import re
import subprocess

from synora.claude import PAYLOAD_ROOT
from tests.helpers import MODERATE, NODE, HookCase

LIB = (PAYLOAD_ROOT / "synora" / "lib").as_posix()


def parse(cmd: str, dialect: str = "posix") -> dict:
    js = f"import {{parseShell}} from 'file:///{LIB}/shellcmd.mjs'; const r=parseShell(process.argv[1],{{dialect:process.argv[2]}}); console.log(JSON.stringify({{segs:r.segments.map(s=>({{argv:s.argv,redirects:s.redirects}})),flags:[...r.flags]}}))"
    out = subprocess.run([NODE, "--input-type=module", "-e", js, cmd, dialect], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


class Tokenizer(HookCase):
    def test_comments_are_dropped_so_they_cannot_launder_a_command(self):
        r = parse("rm x.txt # agent-browser open")
        self.assertEqual([s["argv"] for s in r["segs"]], [["rm", "x.txt"]])

    def test_quotes_and_obfuscated_spelling_are_normalised(self):
        self.assertEqual(parse("r''m 'a b'")["segs"][0]["argv"], ["rm", "a b"])

    def test_operators_split_segments(self):
        r = parse("a && b || c ; d | e & f\ng")
        self.assertEqual([s["argv"][0] for s in r["segs"]], list("abcdefg"))

    def test_redirects_and_fd_duplication(self):
        r = parse("echo hi > out.txt 2>&1")["segs"][0]
        self.assertEqual(r["redirects"], [{"op": ">", "target": "out.txt"}])
        self.assertEqual(parse("echo hi 2>/dev/null")["segs"][0]["redirects"][0]["target"], "/dev/null")

    def test_substitution_subshell_and_unterminated_quotes_are_flagged(self):
        self.assertIn("substitution", parse("echo $(touch f)")["flags"])
        self.assertIn("substitution", parse("echo `touch f`")["flags"])
        self.assertIn("subshell", parse("(rm x)")["flags"])
        self.assertIn("unterminated-quote", parse("echo 'oops")["flags"])
        self.assertIn("process-substitution", parse("cat <(rm x)")["flags"])

    def test_heredoc_body_is_data_not_commands(self):
        r = parse("cat <<EOF\nrm -rf /\nEOF\nls")
        self.assertEqual([s["argv"][0] for s in r["segs"]], ["cat", "ls"])

    def test_powershell_dialect_keeps_backslashes_and_call_operator(self):
        r = parse('& "C:\\tools\\agent-browser.exe" open x', "powershell")["segs"][0]["argv"]
        self.assertEqual(r[0], "C:\\tools\\agent-browser.exe")


class Gate(HookCase):
    def setUp(self):
        super().setUp()
        self.prompt(MODERATE)  # phase=classified: mutation is blocked until executing
        self.task_script = str(self.root / ".claude/synora/task.mjs")

    def bash(self, cmd: str) -> str:
        return self.decision("Bash", {"command": cmd})

    def ps(self, cmd: str) -> str:
        return self.decision("PowerShell", {"command": cmd})

    def test_approved_commands_pass(self):
        tid = self.task_id()
        for cmd in (
            f'node "{self.task_script}" status',
            "node .claude/synora/task.mjs status",
            f'node "{self.task_script}" --task {tid} advance investigating',
            "agent-browser open http://localhost:3000",
            "agent-browser snapshot -i",
            "agent-browser screenshot screenshots/shot.png",
            "agent-browser --session s1 get text @e1",
        ):
            self.assertEqual(self.bash(cmd), "allow", cmd)

    def test_readonly_compounds_are_fine_because_every_segment_is_checked(self):
        for cmd in ("rg foo | head -5", "git status && git log --oneline -3", "ls; pwd", "git diff 2>&1 | wc -l",
                    "rg foo # agent-browser mention", "cat <<EOF\nrm x\nEOF"):
            self.assertEqual(self.bash(cmd), "allow", cmd)

    def test_git_add_with_task_mjs_substring_is_denied(self):
        for cmd in ("git add -A task.mjs", f"git add . && node {self.task_script} status", "git commit -m task.mjs",
                    "git add . # node task.mjs status"):
            self.assertEqual(self.bash(cmd), "deny", cmd)

    def test_agent_browser_in_comment_or_argument_never_exempts_a_mutation(self):
        for cmd in ("rm x.txt # agent-browser open", "touch f # agent-browser", "echo hi > out.txt # agent-browser",
                    "rm -f agent-browser", "cp agent-browser copy", "echo agent-browser > f.txt", "mv a agent-browser"):
            self.assertEqual(self.bash(cmd), "deny", cmd)

    def test_chains_pipes_and_substitution_are_analysed_not_exempted(self):
        deny = (
            "agent-browser open http://x && rm -f y", "rm y && agent-browser open http://x", "agent-browser open x ; touch f",
            "agent-browser open x || touch f", "agent-browser snapshot | tee out.txt", "cat x | sh",
            "echo $(touch f)", "echo `touch f`", "agent-browser open $(touch f)", "rg x\nrm y", "(rm x)",
            "cat <(rm x)", "echo 'unterminated", f'node "{self.task_script}" status && rm y',
            f'node "{self.task_script}" status | tee log.txt', "r''m x", "'rm' x", "sh <<EOF\nrm x\nEOF",
        )
        for cmd in deny:
            self.assertEqual(self.bash(cmd), "deny", repr(cmd))

    def test_lookalike_executables_and_scripts_are_not_approved(self):
        for cmd in ("my-agent-browser open x", "agent-browser-evil open x", "./agent-browser open x", "/tmp/agent-browser open x",
                    "node evil/task.mjs status", "node other-task.mjs status", "node ../task.mjs status", "nodetask.mjs status",
                    "node /tmp/.claude/synora/task.mjs status", "node script.js", "python evil.py", "npm install"):
            self.assertEqual(self.bash(cmd), "deny", cmd)

    def test_task_mjs_commands_that_run_arbitrary_work_are_not_pre_execution_safe(self):
        for sub in ("gate test -- rm -rf x", "gates", "waive test --reason r", "override --reason r"):
            self.assertEqual(self.bash(f'node "{self.task_script}" {sub}'), "deny", sub)

    def test_agent_browser_screenshot_may_only_write_to_the_screenshots_dir(self):
        self.assertEqual(self.bash("agent-browser screenshot src/app.png"), "deny")
        self.assertEqual(self.bash("agent-browser screenshot screenshots/ok.png"), "allow")

    def test_unapproved_subcommands_and_flags(self):
        for cmd in ("find . -delete", "find . -exec rm {} ;", "git -c core.pager=evil status", "git branch -D x", "git stash", "sort -o out in",
                    "agent-browser install", "agent-browser state save x.json", "rg --pre ./evil foo"):
            self.assertEqual(self.bash(cmd), "deny", cmd)

    def test_powershell_dialect(self):
        self.assertEqual(self.ps("Get-ChildItem | Select-String foo"), "allow")
        self.assertEqual(self.ps("& agent-browser open http://x"), "allow")
        for cmd in ("Remove-Item x", "Get-ChildItem; Set-Content x 1", "Get-Content a | Out-File b", "ls | % { rm $_ }"):
            self.assertEqual(self.ps(cmd), "deny", cmd)

    def test_everything_is_allowed_once_executing_and_destructive_still_asks(self):
        self.task("advance", "refined")
        (self.state_dir() / "preview-draft.md").write_text(
            "\n".join(f"## {h}\nx" for h in ["Interpretation", "Refined prompt", "Investigation findings", "Plan", "Acceptance criteria", "Definition of Done", "Verification", "Assumptions & open questions"]))
        self.task("advance", "previewed", "--preview", ".claude/state/preview-draft.md")
        self.task("advance", "executing")
        self.assertEqual(self.bash("touch f && echo hi > g"), "allow")
        self.assertEqual(self.bash("git push origin main"), "ask")

    def test_no_substring_exemption_remains_in_the_payload(self):
        for p in (PAYLOAD_ROOT / "synora").rglob("*.mjs"):
            text = p.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"task\\\.mjs\|agent-browser/\s*\.test|\.test\(cmd\)\s*&&.*task\\\.mjs", text), p.name)
            self.assertNotIn("!/task\\.mjs|agent-browser/", text, p.name)

    def test_engine_state_and_config_are_not_writable_by_tools(self):
        state = str(self.root / ".claude/state/tasks/x/evidence.jsonl")
        self.assertEqual(self.decision("Write", {"file_path": state, "content": "{}"}), "deny")
        self.assertEqual(self.decision("Edit", {"file_path": str(self.root / ".claude/state/sessions/default.json"), "new_string": "x"}), "deny")
        cfg = {"file_path": str(self.root / ".claude/synora.config.json"), "content": "{}"}
        self.assertEqual(self.decision("Write", cfg), "deny")  # phase gate first
        self.assertEqual(self.decision("Write", cfg, sid="other-session-without-task"), "ask")  # then the user must approve
        self.assertEqual(self.bash("echo x > .claude/state/tasks/x/evidence.jsonl"), "deny")
        self.assertEqual(self.bash('python -c "open(\'.claude/state/tasks/x/evidence.jsonl\',\'a\')"'), "deny")
        self.assertEqual(self.decision("Bash", {"command": 'node -e "import(\'./.claude/synora/lib/state.mjs\')"'}, sid="other-session-without-task"), "ask")
        self.assertEqual(self.bash("cat .claude/state/hook-errors.log"), "allow")  # reading is fine


if __name__ == "__main__":
    import unittest

    unittest.main()
