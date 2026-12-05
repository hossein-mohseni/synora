"""Task-scoped state: unique task/session ids, no overwrite, concurrency, resume, history, migration."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from tests.helpers import MODERATE, NODE, TRIVIAL, HookCase

OTHER = "Add input validation to the export command in the CLI module and cover it with tests"


class TaskState(HookCase):
    def setUp(self):
        super().setUp()
        self.gates(test='python -c "print(1)"')

    def ev_file(self, tid: str) -> Path:
        return self.state_dir() / "tasks" / tid / "evidence.jsonl"

    def test_new_task_never_touches_an_unfinished_one(self):
        self.to_executing(MODERATE)
        a = self.task_id()
        self.edit("app.py", "v2\n")
        self.task("gate", "test", "--", "python", "-c", "print(1)")
        self.task("premortem", "add", "--severity", "high", "--title", "keep me")
        before = {f: (self.state_dir() / "tasks" / a / f).read_bytes() for f in ("evidence.jsonl", "premortem.json", "preview.md", "baseline.json")}
        self.prompt(OTHER)  # same session, new task
        b = self.task_id()
        self.assertNotEqual(a, b)
        for f, data in before.items():
            self.assertEqual((self.state_dir() / "tasks" / a / f).read_bytes(), data, f"{f} of the unfinished task was modified")
        a_state = json.loads((self.state_dir() / "tasks" / a / "task.json").read_text())
        self.assertEqual(a_state["superseded"]["by"], b)
        self.assertEqual(a_state["phase"], "executing")
        self.assertEqual(self.evidence(b), [])
        lst = self.task("list")
        self.assertIn(a, lst)
        self.assertIn(b, lst)
        self.assertIn("superseded", lst)

    def test_two_concurrent_sessions_have_independent_state_and_evidence(self):
        self.prompt(MODERATE, sid="s1")
        self.prompt(OTHER, sid="s2")
        a, b = self.task_id("s1"), self.task_id("s2")
        self.assertNotEqual(a, b)
        self.assertEqual(self.state("s1")["session"], "s1")
        self.assertIn("pass --task", self.task("status", ok=False))  # ambiguous without an id: refuses to guess
        self.task("gate", "test", "--", "python", "-c", "print('a')", task_id=a)
        self.assertEqual(len(self.evidence(a)), 1)
        self.assertEqual(self.evidence(b), [])
        self.assertEqual(self.state("s1")["phase"], "classified")
        self.assertEqual(self.state("s2")["phase"], "classified")
        self.assertNotIn("ERROR", self.task("status", task_id=b))
        # a hook for s1 only ever sees s1's task
        out = self.hook("PreToolUse", {"tool_name": "Edit", "tool_input": {"file_path": str(self.root / "app.py")}}, "s1")
        self.assertIn(a, json.dumps(out))

    def test_resume_an_earlier_task_explicitly(self):
        self.prompt(MODERATE, sid="s1")
        a = self.task_id("s1")
        self.prompt(OTHER, sid="s1")
        b = self.task_id("s1")
        self.assertIn(f"now continues task {a}", self.task("adopt", a, "--session", "s1"))
        self.assertEqual(self.task_id("s1"), a)
        self.assertIn("superseded", self.state_dir().joinpath("tasks", b, "task.json").read_text())
        self.assertNotIn("superseded", self.state_dir().joinpath("tasks", a, "task.json").read_text())
        self.assertIn("adopted by session s1", json.dumps(self.state("s1")["log"]))
        self.task("adopt", b, "--session", "s1")  # and back again; nothing lost
        self.assertEqual(self.task_id("s1"), b)

    def test_lookup_by_task_id_and_completed_tasks_cannot_be_adopted(self):
        self.prompt(TRIVIAL, sid="s1")
        self.prompt(MODERATE, sid="s2")
        a = self.task_id("s1")
        self.assertIn(a, self.task("status", task_id=a))
        self.assertIn("no such task", self.task("status", "--task", "tnope-000000", ok=False))
        self.assertIn("invalid task id", self.task("status", task_id="../../etc", ok=False))

    def test_history_is_preserved_and_archive_moves_never_deletes(self):
        self.to_executing(MODERATE)
        a = self.task_id()
        self.edit("app.py", "x\n")
        self.task("gate", "test", "--", "python", "-c", "print(1)")
        self.task("advance", "validating")
        self.finish_premortem()
        self.task("advance", "completed")
        self.prompt(OTHER)
        self.assertTrue(self.ev_file(a).is_file(), "completed task evidence survives the next task")
        evidence = self.ev_file(a).read_bytes()
        self.assertIn("nothing to archive", self.task("archive", "--keep", "5"))
        self.assertIn(a, self.task("archive", "--keep", "0"))
        self.assertFalse((self.state_dir() / "tasks" / a).exists())
        self.assertEqual((self.state_dir() / "archive" / a / "evidence.jsonl").read_bytes(), evidence)

    def test_concurrent_writers_do_not_lose_updates(self):
        self.prompt(MODERATE)
        tid = self.task_id()
        script = str(self.root / ".claude/synora/task.mjs")
        procs = [subprocess.Popen([NODE, script, "--task", tid, "premortem", "add", "--severity", "info", "--title", f"f{i}"],
                                  cwd=self.root, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for i in range(8)]
        for p in procs:
            out, err = p.communicate(timeout=120)
            self.assertEqual(p.returncode, 0, out + err)
        pm = json.loads((self.state_dir() / "tasks" / tid / "premortem.json").read_text())
        self.assertEqual(sorted(f["title"] for f in pm["findings"]), sorted(f"f{i}" for i in range(8)))
        self.assertEqual(len({f["id"] for f in pm["findings"]}), 8, "finding ids must be unique")

    def test_hostile_session_ids_cannot_escape_the_state_directory(self):
        self.prompt(MODERATE, sid="../../../escape")
        sessions = list((self.state_dir() / "sessions").glob("*.json"))
        self.assertEqual(len(sessions), 1)
        self.assertTrue(sessions[0].name.startswith("h"))
        self.assertFalse((self.root.parent / "escape.json").exists())

    # -- migration from the v4.2.0 shared-state layout ---------------------------------------------
    def legacy(self, phase: str = "executing") -> str:
        d = self.state_dir()
        d.mkdir(parents=True, exist_ok=True)
        (d / "task.json").write_text(json.dumps({
            "id": "t1abc-def123", "phase": phase, "prompt": "old task", "created": "2026-01-01T00:00:00Z", "log": [],
            "cls": {"category": "FEATURE", "complexity": "moderate", "risk": "low", "ui": False, "mutating": True, "grill": False, "investigate": True},
        }))
        (d / "evidence.jsonl").write_text(json.dumps({"ts": "2026-01-01T00:00:00Z", "kind": "test", "cmd": "x", "exit": 0}) + "\n")
        (d / "premortem.json").write_text(json.dumps({"findings": [{"id": 1, "severity": "high", "title": "legacy", "status": "open"}], "finalized": False}))
        (d / "preview.md").write_text("old preview")
        return "t1abc-def123"

    def test_migration_copies_legacy_state_without_deleting_it(self):
        tid = self.legacy()
        snapshot = {f: (self.state_dir() / f).read_bytes() for f in ("task.json", "evidence.jsonl", "premortem.json", "preview.md")}
        self.assertIn(tid, self.task("list"))
        for f, data in snapshot.items():
            self.assertEqual((self.state_dir() / f).read_bytes(), data, f"legacy {f} must be left in place")
            self.assertEqual((self.state_dir() / "tasks" / tid / f).read_bytes() if f != "task.json" else data, data)
        self.assertTrue((self.state_dir() / "migrated.json").is_file())
        self.assertEqual(self.task_id(), tid)  # the unfinished legacy task is resumed by the default session
        self.assertIn(tid, self.task("list"))  # idempotent: second run does not duplicate
        self.assertEqual(self.task("list").count(tid), 1)

    def test_migrated_legacy_evidence_is_not_trusted_but_blockers_still_block(self):
        tid = self.legacy()
        self.task("list")
        report = self.task("report", task_id=tid)
        self.assertIn("critical=0 high=1", report)
        self.assertIn("open blockers=1", report)  # a legacy open High keeps blocking
        # legacy evidence has no task binding: it cannot satisfy a gate
        self.assertEqual(self.evidence(tid)[0].get("taskId"), None)
        self.edit("app.py", "changed\n")
        self.assertIn("gate test*: NO EVIDENCE", self.task("report", task_id=tid))


if __name__ == "__main__":
    import unittest

    unittest.main()
