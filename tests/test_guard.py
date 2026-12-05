"""merge-guard (CI): blocks on unapproved required manual tests and open Critical/High pre-mortem findings."""
from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

GUARD = Path(__file__).resolve().parent.parent / "synora" / "payload" / "claude" / "synora" / "guard.mjs"


def run_guard(root: Path) -> subprocess.CompletedProcess:
    return subprocess.run(["node", str(GUARD), str(root)], capture_output=True, text=True, timeout=30)


class GuardCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / ".synora" / "manual-tests").mkdir(parents=True)
        (self.root / ".synora" / "quality").mkdir(parents=True)

    def manual(self, status, required="yes"):
        (self.root / ".synora/manual-tests/t.md").write_text(f"# Manual Test: t\nStatus: {status}\nRequired for merge: {required}\n", encoding="utf-8")

    def premortem(self, n):
        (self.root / ".synora/quality/premortem-1.md").write_text(f"# Pre-mortem 1\nOpen Critical/High: {n}\n", encoding="utf-8")

    def test_empty_repo_passes(self):
        self.assertEqual(run_guard(self.root).returncode, 0)

    def test_pending_required_manual_test_blocks(self):
        self.manual("PENDING")
        r = run_guard(self.root)
        self.assertEqual(r.returncode, 1)
        self.assertIn("PENDING", r.stderr)

    def test_failed_blocks_and_approved_passes(self):
        self.manual("FAILED")
        self.assertEqual(run_guard(self.root).returncode, 1)
        self.manual("APPROVED")
        self.assertEqual(run_guard(self.root).returncode, 0)

    def test_optional_pending_does_not_block(self):
        self.manual("PENDING", required="no")
        self.assertEqual(run_guard(self.root).returncode, 0)

    def test_open_critical_high_blocks(self):
        self.premortem(2)
        self.assertEqual(run_guard(self.root).returncode, 1)
        self.premortem(0)
        self.assertEqual(run_guard(self.root).returncode, 0)


if __name__ == "__main__":
    unittest.main()
