"""Mutation detection is tool-independent: Bash/Python/shell changes owe the same gates as Edit."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

from tests.helpers import MODERATE, HookCase

PASS = 'python -c "print(1)"'
DELETE = "del app.py" if os.name == "nt" else "rm app.py"


class Detection(HookCase):
    def start(self, text: str = MODERATE, **gates: str) -> None:
        self.gates(**(gates or {"test": PASS}))
        self.to_executing(text)

    def owed(self) -> set[str]:
        """Gate kinds the report marks as required (`gate test*: ...`)."""
        return set(re.findall(r"^gate (\w+)\*:", self.task("report"), re.M))

    def changed(self) -> list[str]:
        self.task("report")  # settles detection onto the task
        return sorted(f["path"] for f in self.state()["changes"]["files"])


class GitDetection(Detection):
    use_git = True

    def test_bash_modification_triggers_gates(self):
        self.start()
        self.assertEqual(self.owed(), set())
        self.shell('echo "# via shell" >> app.py')  # no Edit/Write tool event fired
        self.assertEqual(self.owed(), {"test"})
        self.assertEqual(self.hook("Stop", {}).get("decision"), "block")

    def test_python_modification_triggers_gates(self):
        self.start()
        subprocess.run([sys.executable, "-c", "open('app.py','a').write('# py\\n')"], cwd=self.root, check=True)
        self.assertEqual(self.owed(), {"test"})
        self.assertEqual(self.changed(), ["app.py"])

    def test_new_file_created_by_shell_triggers_gates(self):
        self.start()
        self.shell("echo hi > created.py")
        self.assertEqual(self.owed(), {"test"})
        self.assertEqual(self.changed(), ["created.py"])

    def test_deleted_file_triggers_gates(self):
        self.start()
        self.shell(DELETE)
        self.assertEqual(self.owed(), {"test"})
        self.assertEqual(self.state()["changes"]["files"][0]["s"], "D")

    def test_no_actual_changes_owes_nothing(self):
        self.start()
        self.assertEqual(self.owed(), set())
        self.assertEqual(self.hook("Stop", {}), {})
        self.assertIn("no gates required", self.task("gates"))

    def test_preexisting_user_changes_are_not_attributed_to_the_task(self):
        (self.root / "README.md").write_text("# user edit\n")
        (self.root / "notes.txt").write_text("user scratch\n")
        (self.root / "app.py").write_text("print('user wip')\n")
        self.start()
        self.assertEqual(self.changed(), [])
        self.assertEqual(self.owed(), set())
        self.assertEqual(self.hook("Stop", {}), {})
        self.shell('echo "# task edit" >> app.py')  # touching an already-dirty file IS the task's change
        self.assertEqual(self.changed(), ["app.py"])
        self.assertEqual(self.owed(), {"test"})

    def test_rename_and_commit_are_detected(self):
        self.start()
        self.git("mv", "app.py", "core.py")
        self.assertEqual(self.changed(), ["app.py", "core.py"])
        self.git("commit", "-q", "-m", "rename")  # work hidden in a commit is still the task's work
        self.assertEqual(self.changed(), ["app.py", "core.py"])
        self.assertEqual(self.owed(), {"test"})

    def test_ignored_generated_files_count_but_do_not_churn_evidence(self):
        (self.root / ".gitignore").write_text(".claude/state/\n__pycache__/\ndist/\n")
        self.git("commit", "-qam", "ignore dist")
        self.start()
        (self.root / "dist").mkdir()
        (self.root / "dist/a.js").write_text("1")
        self.assertEqual(self.owed(), {"test"})
        fp = self.state()["changes"]["fingerprint"]
        (self.root / "dist/b.js").write_text("2")
        self.task("report")
        self.assertEqual(self.state()["changes"]["fingerprint"], fp)

    def test_detection_evidence_is_preserved(self):
        self.start()
        self.shell("echo hi > created.py")
        self.task("report")
        log = (self.state_dir() / "tasks" / self.task_id() / "changes.jsonl").read_text()
        self.assertIn("created.py", log)
        self.assertEqual(json.loads(log.splitlines()[-1])["mode"], "git")

    def test_files_a_gate_creates_do_not_make_earlier_gates_stale(self):
        self.start(test="python -c \"open('gate-out.tmp','w').write('x')\"", lint=PASS)
        self.edit("app.py", "print('v2')\n")
        self.task("advance", "validating")
        self.task("gate", "test", "--", "python", "-c", "open('gate-out.tmp','w').write('x')")
        self.task("gate", "lint", "--", "python", "-c", "open('gate-out2.tmp','w').write('y')")
        self.finish_premortem()
        self.assertIn("phase=completed", self.task("advance", "completed"))

    def test_tool_tracked_edits_still_count_even_if_detection_cannot_see_them(self):
        self.start()
        self.hook("PostToolUse", {"tool_name": "Edit", "tool_input": {"file_path": str(self.root / "elsewhere.py")}})
        self.assertEqual(self.owed(), {"test"})


class NoGitDetection(Detection):
    def test_fs_mode_detects_shell_changes(self):
        (self.root / "app.py").write_text("v1\n")
        self.start()
        self.assertEqual(self.owed(), set())
        self.shell("echo hi > created.py")
        self.assertEqual(self.owed(), {"test"})
        self.assertEqual(self.state()["changes"]["mode"], "fs")
        self.assertEqual(self.changed(), ["created.py"])

    def test_unverifiable_project_fails_closed_for_mutating_tasks_only(self):
        for i in range(6):
            (self.root / f"f{i}.txt").write_text("x")
        self.env["SYNORA_MAX_FILES"] = "3"
        self.start()  # mutating task, tree too big to prove "no change"
        out = self.task("report")
        self.assertIn("cannot be verified", out)
        self.assertEqual(self.state()["changes"]["mode"], "unverifiable")
        self.assertEqual(self.owed(), {"test"})
        # a plain question in the same project owes nothing
        self.prompt("Explain how the CLI parses its flags")
        tid = self.task_id()
        out = self.task("report", task_id=tid)
        self.assertNotIn("gate test*", out)


if __name__ == "__main__":
    import unittest

    unittest.main()
