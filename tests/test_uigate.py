"""UI gate: evidence is a structured record of REAL agent-browser executions, not text or files.

A fake `agent-browser` binary (SYNORA_AGENT_BROWSER_BIN) stands in for the real one so every failure mode is
reproducible; the recording shim, run records and verification are the production code paths.
"""
from __future__ import annotations

import json
import os
import stat
from pathlib import Path

from tests.helpers import UI_TASK, HookCase

PNG_B64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
FAKE_JS = """
import fs from "node:fs";
import path from "node:path";
const a = process.argv.slice(2);
const cmd = a[0];
const fails = (process.env.FAKE_AB_FAIL || "").split(",");
if (fails.includes(cmd)) { console.error("fake agent-browser: " + cmd + " failed"); process.exit(3); }
if (cmd === "screenshot") {
  const p = a[a.length - 1];
  fs.mkdirSync(path.dirname(p), { recursive: true });
  if (process.env.FAKE_AB_NOSHOT !== "1") fs.writeFileSync(p, process.env.FAKE_AB_BADPNG === "1" ? Buffer.from("png") : Buffer.from("%s", "base64"));
  console.log("Screenshot saved to " + p);
} else if (cmd === "is") console.log("true");
else if (cmd === "get") console.log("Hello");
else console.log("ok " + cmd);
""" % PNG_B64


class UiGate(HookCase):
    def setUp(self):
        super().setUp()
        d = self.root.parent / (self.root.name + "-fake")
        d.mkdir()
        self.addCleanup(lambda: __import__("shutil").rmtree(d, ignore_errors=True))
        (d / "fake.mjs").write_text(FAKE_JS)
        if os.name == "nt":
            launcher = d / "fake-ab.cmd"
            launcher.write_text(f'@echo off\r\nnode "{d / "fake.mjs"}" %*\r\n')
        else:
            launcher = d / "fake-ab"
            launcher.write_text(f'#!/bin/sh\nexec node "{d / "fake.mjs"}" "$@"\n')
            launcher.chmod(launcher.stat().st_mode | stat.S_IEXEC)
        self.env["SYNORA_AGENT_BROWSER_BIN"] = str(launcher)
        self.shot = self.root / "screenshots" / "ui.png"
        self.gates(test='python -c "print(1)"')
        self.write_helper("forge.py", "import base64,pathlib,sys\n"
                          f"p=pathlib.Path(sys.argv[1]); p.parent.mkdir(exist_ok=True); p.write_bytes(base64.b64decode('{PNG_B64}'))\n")
        self.write_helper("overwrite.py", "import pathlib,sys\np=pathlib.Path(sys.argv[1]); p.write_bytes(p.read_bytes()+b'\\0')\n")

    def write_helper(self, name: str, text: str) -> None:
        (self.root.parent / (self.root.name + "-fake") / name).write_text(text)

    def helper(self, name: str, arg: Path) -> str:
        return f'python "{self.root.parent / (self.root.name + "-fake") / name}" "{arg}"'

    # ------------------------------------------------------------------------------------
    def ui_task(self) -> str:
        self.to_executing(UI_TASK)
        self.edit("styles.css", "button { color: red; }\n")
        return self.task_id()

    def good(self, extra: str = "") -> str:
        return (f'agent-browser open http://localhost:3000 && agent-browser snapshot -i && agent-browser click @e1 && '
                f'agent-browser get text @e2 && agent-browser is visible @e2 && agent-browser screenshot "{self.shot}"{extra} && agent-browser close')

    def gate(self, cmd: str, ok: bool = True, **kw) -> str:
        return self.task("gate", "ui", "--", cmd, ok=ok, **kw)

    def attempt_completion(self, ok: bool) -> str:
        self.task("gate", "test", "--", "python", "-c", "print(1)")
        if self.state()["phase"] == "executing":
            self.task("advance", "validating")
        self.finish_premortem()
        return self.task("advance", "completed", ok=ok)

    def complete(self) -> str:
        return self.attempt_completion(True)

    def completion_problems(self) -> str:
        return self.attempt_completion(False)

    # -- real, successful execution ----------------------------------------------------------
    def test_real_successful_execution_passes_and_completes(self):
        self.ui_task()
        out = self.gate(self.good())
        self.assertIn("gate ui: PASS", out)
        ev = [e for e in self.evidence() if e["kind"] == "ui"][-1]
        self.assertEqual(ev["source"], "gate-runner")
        self.assertEqual(ev["status"], "passed")
        self.assertGreaterEqual(ev["ui"]["invocations"], 7)
        self.assertTrue({"open", "snapshot", "click", "get", "is", "screenshot"} <= set(ev["ui"]["commands"]))
        shot = ev["ui"]["screenshots"][0]
        self.assertTrue((self.root / shot["artifact"]).is_file())
        self.assertEqual((shot["type"], shot["w"], shot["h"]), ("png", 1, 1))
        self.assertTrue((self.state_dir() / "tasks" / self.task_id() / "ui" / ev["runId"] / "invocations.jsonl").is_file())
        self.assertIn("phase=completed", self.complete())

    # -- failures -----------------------------------------------------------------------------
    def test_failed_agent_browser_execution_fails_the_gate(self):
        self.ui_task()
        self.env["FAKE_AB_FAIL"] = "click"
        out = self.gate(self.good(), ok=False)
        self.assertIn("gate ui: FAIL", out)
        self.assertIn("failed (exit 3)", out)
        self.assertIn("ui", self.completion_problems())

    def test_agent_browser_only_mentioned_in_a_comment_is_not_evidence(self):
        self.ui_task()
        out = self.gate('python -c "pass  # agent-browser open; agent-browser screenshot"', ok=False)
        self.assertIn("never invoked", out)
        script = self.root / "ui_script.py"
        script.write_text("# drives agent-browser open/snapshot/screenshot\nimport sys\nsys.exit(0)\n")
        self.assertIn("never invoked", self.gate(f'python "{script}"', ok=False))

    def test_fake_screenshot_without_execution_is_rejected(self):
        self.ui_task()
        cmd = (f'agent-browser open http://x && agent-browser snapshot -i && agent-browser get text @e1 && {self.helper("forge.py", self.shot)}')
        out = self.gate(cmd, ok=False)
        self.assertIn("no screenshot was captured by an agent-browser invocation", out)
        out = self.gate(self.helper("forge.py", self.shot), ok=False)  # nothing but a PNG
        self.assertIn("never invoked", out)

    def test_screenshot_modified_after_capture_is_rejected(self):
        self.ui_task()
        out = self.gate(self.good(f' && {self.helper("overwrite.py", self.shot)}'), ok=False)
        self.assertIn("modified after agent-browser captured it", out)

    def test_invalid_image_and_missing_file_are_rejected(self):
        self.ui_task()
        self.env["FAKE_AB_BADPNG"] = "1"
        self.assertIn("not a valid image", self.gate(self.good(), ok=False))
        self.env.pop("FAKE_AB_BADPNG")
        self.shot.unlink()
        self.env["FAKE_AB_NOSHOT"] = "1"  # agent-browser "succeeds" but no file exists
        self.assertIn("no screenshot was captured", self.gate(self.good(), ok=False))

    def test_missing_assertions_and_missing_screenshot_and_missing_interaction(self):
        self.ui_task()
        no_assert = f'agent-browser open http://x && agent-browser snapshot -i && agent-browser screenshot "{self.shot}"'
        self.assertIn("no assertion/observable check", self.gate(no_assert, ok=False))
        no_shot = "agent-browser open http://x && agent-browser snapshot -i && agent-browser get text @e1"
        self.assertIn("no screenshot was captured", self.gate(no_shot, ok=False))
        no_open = f'agent-browser snapshot -i && agent-browser get text @e1 && agent-browser screenshot "{self.shot}"'
        self.assertIn("required page interaction not executed: agent-browser open", self.gate(no_open, ok=False))
        # extra per-run requirement
        self.assertIn("agent-browser fill", self.task("gate", "ui", "--require", "fill", "--", self.good(), ok=False))

    # -- binding to task / run / tree state -----------------------------------------------------
    def test_screenshot_from_a_different_task_cannot_satisfy_the_gate(self):
        self.ui_task()
        self.gate(self.good())  # task A: a genuine run + screenshot
        task_a = self.task_id()
        a_lines = (self.state_dir() / "tasks" / task_a / "evidence.jsonl").read_text()
        self.to_executing(UI_TASK)  # task B
        self.edit("styles.css", "button { color: blue; }\n")
        # B reuses A's PNG without an agent-browser screenshot of its own
        cmd = 'agent-browser open http://x && agent-browser snapshot -i && agent-browser get text @e1'
        self.assertIn("no screenshot was captured", self.gate(cmd, ok=False))
        # pasting A's evidence into B's log is ignored: evidence is keyed by task id
        with open(self.state_dir() / "tasks" / self.task_id() / "evidence.jsonl", "a") as f:
            f.write(a_lines)
        self.assertIn("gate 'ui': last run FAILED", self.completion_problems())  # A's PASS line is not B's evidence

    def test_stale_ui_evidence_after_further_changes(self):
        self.ui_task()
        self.gate(self.good())
        self.edit("styles.css", "button { color: green; }\n")  # tree changed after the run
        self.assertIn("gate 'ui': evidence is stale", self.completion_problems())
        self.gate(self.good())
        self.assertIn("phase=completed", self.complete())

    def test_hand_written_success_marker_and_tampered_records_are_rejected(self):
        tid = self.ui_task()
        ev = self.state_dir() / "tasks" / tid / "evidence.jsonl"
        ev.write_text(json.dumps({"ts": "2999-01-01T00:00:00Z", "kind": "ui", "cmd": "x", "exit": 0, "taskId": tid, "fingerprint": "x"}) + "\n")
        self.assertIn("evidence not produced by the gate runner", self.completion_problems())
        # a real run, then its run record is edited
        self.gate(self.good())
        run = [e for e in self.evidence() if e.get("runId")][-1]["runId"]
        rec = self.state_dir() / "tasks" / tid / "runs" / f"{run}.json"
        rec.write_text(rec.read_text().replace('"exit": 0', '"exit": 1'))
        self.assertIn("does not match its run record", self.completion_problems())

    def test_screenshot_artifact_altered_after_the_run_is_detected(self):
        self.ui_task()
        self.gate(self.good())
        ev = [e for e in self.evidence() if e["kind"] == "ui"][-1]
        art = self.root / ev["ui"]["screenshots"][0]["artifact"]
        art.write_bytes(art.read_bytes() + b"x")
        self.assertIn("was altered", self.completion_problems())

    # -- Agent Browser unavailable --------------------------------------------------------------
    def test_agent_browser_unavailable_stays_unresolved_and_generates_a_manual_test(self):
        self.ui_task()
        self.env["SYNORA_AGENT_BROWSER_BIN"] = str(self.root / "does-not-exist")
        out = self.gate(self.good(), ok=False)
        self.assertIn("UNRESOLVED", out)
        ev = [e for e in self.evidence() if e["kind"] == "ui"][-1]
        self.assertEqual((ev["status"], ev["exit"]), ("unavailable", 127))
        doc = (self.root / ev["manualTest"]).read_text()
        for needle in ("Status: PENDING", "Required for merge: yes", "## Steps", "## Expected results", "## Evidence required", "styles.css", "Check out the PR head commit"):
            self.assertIn(needle, doc)
        self.assertIn(self.task_id(), doc)
        self.assertNotRegex((out + doc).lower(), r"playwright|puppeteer|cypress|selenium")
        self.assertIn("UNRESOLVED", self.completion_problems())

    def test_unavailable_gate_can_only_be_waived_by_the_user_with_a_manual_test_document(self):
        self.ui_task()
        self.env["SYNORA_AGENT_BROWSER_BIN"] = str(self.root / "does-not-exist")
        self.gate(self.good(), ok=False)
        self.assertEqual(self.decision("Bash", {"command": 'node .claude/synora/task.mjs waive ui --reason "no browser"'}), "ask")
        self.task("waive", "ui", "--reason", "user: no browser available on this machine")
        # the generated manual test document exists for this task, so the waiver is acceptable
        report = self.complete()
        self.assertIn("phase=completed", report)
        self.assertIn("gate ui: WAIVED", report)
        self.assertRegex(report, r"manual tests pending: 1")  # documented is not tested

    def test_waived_ui_gate_without_a_manual_test_is_refused(self):
        self.ui_task()
        self.task("waive", "ui", "--reason", "user says skip")
        self.assertIn("no Manual Test Document", self.completion_problems())
        self.task("manual-test", "--title", "UI by hand", "--step", "open page", "--expect", "looks right")
        self.assertIn("phase=completed", self.complete())


if __name__ == "__main__":
    import unittest

    unittest.main()
