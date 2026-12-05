"""Model identification: exact ids/aliases only. `opusplan` is a hybrid, never "Opus"."""
from __future__ import annotations

import json
import unittest

from tests.helpers import HookCase, js

CASES = {
    "opus": ("alias", "opus"),
    "Opus": ("alias", "opus"),
    "opus[1m]": ("alias", "opus"),
    "sonnet": ("alias", "sonnet"),
    "haiku": ("alias", "haiku"),
    "claude-opus-5-5": ("id", "opus"),
    "claude-sonnet-5": ("id", "sonnet"),
    "claude-haiku-4-5-20251001": ("id", "haiku"),
    "claude-opus-4-1@20250805": ("id", "opus"),
    "claude-3-opus-20240229": ("id", "opus"),
    "us.anthropic.claude-opus-4-1-v1:0": ("id", "opus"),
    "opusplan": ("hybrid", "opusplan"),
    # names that merely CONTAIN a family are not that family
    "my-opus-proxy": ("unknown", "unknown"),
    "opus-lookalike": ("unknown", "unknown"),
    "notclaude-opus": ("unknown", "unknown"),
    "sonnet-opus": ("unknown", "unknown"),
    "default": ("unknown", "unknown"),
    "gpt-5": ("unknown", "unknown"),
    "": ("missing", "unknown"),
}


class Parse(unittest.TestCase):
    def test_exact_ids_and_aliases_and_no_substring_matching(self):
        got = js(f"import {{ parseModel }} from '__LIB__/models.mjs'; console.log(JSON.stringify({json.dumps(list(CASES))}.map(parseModel)));")
        for raw, info in zip(CASES, got):
            self.assertEqual((info["kind"], info["family"]), CASES[raw], raw)

    def test_missing_metadata_is_handled_gracefully(self):
        got = js("import { parseModel, describeModel } from '__LIB__/models.mjs';"
                 "console.log(JSON.stringify([undefined, null, 5, {}].map((m) => describeModel(parseModel(m)))));")
        for d in got:
            self.assertEqual(d["mainIsOpus"], "unknown")
            self.assertIn("cannot verify", d["text"])

    def test_opusplan_follows_permission_mode(self):
        got = js("import { parseModel, describeModel, inheritsOpus } from '__LIB__/models.mjs'; const i = parseModel('opusplan');"
                 "console.log(JSON.stringify(['plan','default','acceptEdits',undefined].map((m) => [describeModel(i, m).active, inheritsOpus(i, m)])));")
        self.assertEqual(got, [["opus", True], ["sonnet", False], ["sonnet", False], ["sonnet-or-opus", False]])

    def test_model_change_is_detected_and_history_kept(self):
        got = js("import { observe } from '__LIB__/models.mjs'; let s = {}; const seen = [];"
                 "for (const m of ['opus', 'opus', 'sonnet', 'opusplan']) { const o = observe(s, m); s = o.session; seen.push(o.changed); }"
                 "console.log(JSON.stringify({ seen, history: s.modelHistory.map((h) => h.model) }));")
        self.assertEqual(got["seen"], [False, False, True, True])
        self.assertEqual(got["history"], ["opus", "sonnet", "opusplan"])


class Diagnostics(HookCase):
    def start(self, model=None, **extra) -> str:
        payload = {**extra, **({"model": model} if model is not None else {})}
        return self.hook("SessionStart", payload)["hookSpecificOutput"]["additionalContext"]

    def test_opus_is_the_orchestrator(self):
        msg = self.start("claude-opus-5-5")
        self.assertNotIn("WARNING", msg)
        self.assertNotIn("diagnostic", msg)

    def test_sonnet_and_haiku_warn_that_the_orchestrator_is_not_opus(self):
        for m in ("sonnet", "claude-haiku-4-5"):
            self.assertIn("WARNING: orchestrator should run Opus", self.start(m), m)

    def test_opusplan_is_reported_as_hybrid_not_as_opus(self):
        msg = self.start("opusplan", permission_mode="default")
        self.assertIn("opusplan (hybrid)", msg)
        self.assertIn("EXECUTES with Sonnet", msg)
        self.assertIn("synora-architect", msg)  # visible escalation path to the Opus advisor
        self.assertNotIn("WARNING", msg)
        self.assertIn("Sonnet", self.task("model"))

    def test_opusplan_subagent_routing_follows_the_mode(self):
        self.start("opusplan", permission_mode="default")
        gp = {"subagent_type": "general-purpose"}
        self.assertEqual(self.decision("Agent", gp, permission_mode="default"), "allow")  # executing with Sonnet
        self.assertEqual(self.decision("Agent", gp, permission_mode="plan"), "deny")  # plan mode runs Opus: would inherit it

    def test_unknown_and_missing_metadata_give_a_visible_diagnostic_and_keep_routing(self):
        self.assertIn("unrecognised model 'my-opus-proxy'", self.start("my-opus-proxy"))
        self.assertIn("model metadata unavailable", self.start(None))
        # hard guards still work without knowing the model
        self.assertEqual(self.decision("Agent", {"subagent_type": "synora-implementer", "model": "opus"}), "deny")
        self.assertEqual(self.decision("Agent", {"subagent_type": "general-purpose"}), "allow")

    def test_model_changes_are_reported_and_recorded(self):
        self.start("claude-opus-5-5")
        self.assertIn("Model changed since last SessionStart: 'claude-opus-5-5' -> 'sonnet'", self.start("sonnet"))
        self.prompt("fix typo in README", model="opusplan")  # a change observed on a later prompt is recorded too
        hist = self.task("model")
        self.assertIn("claude-opus-5-5 -> sonnet -> opusplan", hist)

    def test_substring_lookalike_is_not_treated_as_opus_for_general_purpose(self):
        self.start("my-opus-proxy")
        self.assertEqual(self.decision("Agent", {"subagent_type": "general-purpose"}), "allow")


if __name__ == "__main__":
    unittest.main()
