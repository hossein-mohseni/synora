"""unittest wrapper for the agent-browser UI check. SKIPPED (never passed) when agent-browser is absent."""
from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from tests.ui import ui_check


class RefHelper(unittest.TestCase):
    """Pure-Python guards for the check's own helpers (run everywhere, no browser needed)."""

    SNAP = '- heading "T" [level=1, ref=e1]\n- textbox "Name" [required, ref=e3]\n- button "Greet" [ref=e4]'

    def test_ref_parses_snapshot(self):
        self.assertEqual(ui_check.ref(self.SNAP, "button", "Greet"), "@e4")
        self.assertEqual(ui_check.ref(self.SNAP, "textbox", "Name"), "@e3")

    def test_missing_element_fails_loudly(self):
        with self.assertRaises(ui_check.UIFailure):
            ui_check.ref(self.SNAP, "button", "Nope")


@unittest.skipUnless(shutil.which("agent-browser"), "agent-browser not installed: UI NOT verified (this is a skip, not a pass)")
class AgentBrowserE2E(unittest.TestCase):
    def test_fixture_flows(self):
        with tempfile.TemporaryDirectory() as d:
            shot = Path(d) / "shot.png"
            ui_check.run(shot)
            self.assertGreater(shot.stat().st_size, 0)


if __name__ == "__main__":
    unittest.main()
