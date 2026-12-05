"""Classification keeps four things apart: category / changes-repo-state / changes-UI / UI-validation-required."""
from __future__ import annotations

import json
import unittest

from tests.helpers import HookCase, js


def classify(*prompts: str) -> list[dict]:
    return js(f"import {{ classify }} from '__LIB__/classify.mjs'; console.log(JSON.stringify({json.dumps(list(prompts))}.map(classify)));")


class Classification(unittest.TestCase):
    def check(self, prompt: str, *, ui: bool, ui_change: bool, mutating: bool):
        c = classify(prompt)[0]
        self.assertEqual((c["ui"], c["uiChange"], c["mutating"]), (ui, ui_change, mutating), f"{prompt!r} -> {c}")

    def test_ui_changes_are_mutating_even_when_the_category_is_general(self):
        for p in ("make the button blue", "change the button color to green", "adjust the page layout so the sidebar collapses",
                  "tweak the css padding on the navbar", "rework the Modal component", "make the dialog close when Escape is pressed",
                  "hide the footer on mobile", "center the dashboard widget"):
            with self.subTest(p):
                self.check(p, ui=True, ui_change=True, mutating=True)
        self.assertEqual(classify("make the button blue")[0]["category"], "GENERAL")  # category alone would have skipped the gate

    def test_ui_bug_fix(self):
        self.check("fix the button that is misaligned in the page layout", ui=True, ui_change=True, mutating=True)
        self.check("Fix the broken dropdown menu in the navbar", ui=True, ui_change=True, mutating=True)

    def test_ui_research_only_does_not_change_anything(self):
        for p in ("explain how the dashboard layout works", "what color is the button?", "review the button component",
                  "why does the sidebar collapse on small screens", "list the css files that style the navbar"):
            with self.subTest(p):
                self.check(p, ui=True, ui_change=False, mutating=False)

    def test_question_that_also_asks_for_the_change_is_a_change(self):
        self.check("explain the layout and then fix the overflowing button", ui=True, ui_change=True, mutating=True)

    def test_backend_only_is_mutating_without_ui(self):
        self.check("add a retry to the database client", ui=False, ui_change=False, mutating=True)
        self.check("explain how the retry works", ui=False, ui_change=False, mutating=False)

    def test_model_reclassification_can_only_raise_ui(self):
        out = js("import { classify, raise } from '__LIB__/classify.mjs'; console.log(JSON.stringify(raise(classify('add a retry to the database client'), { ui: true })));")
        self.assertTrue(out["ui"] and out["uiChange"])
        out = js("import { classify, raise } from '__LIB__/classify.mjs'; console.log(JSON.stringify(raise(classify('make the button blue'), { ui: false })));")
        self.assertTrue(out["ui"] and out["uiChange"])


class UiGateRequirement(HookCase):
    def setUp(self):
        super().setUp()
        self.gates(test='python -c "print(1)"')

    def required(self, text: str, file: str, body: str = "x\n") -> str:
        self.to_executing(text)
        self.edit(file, body)
        return self.task("report")

    def test_ui_prompt_that_edits_code_owes_the_ui_gate(self):
        self.assertIn("gate ui*:", self.required("make the button blue", "app.py"))

    def test_ui_file_edit_owes_the_ui_gate_even_for_a_non_ui_prompt(self):
        self.assertIn("gate ui*:", self.required("add a retry to the database client in the module", "styles.css", "a{}\n"))

    def test_backend_change_owes_test_but_not_ui(self):
        r = self.required("add a retry to the database client in the module", "app.py")
        self.assertIn("gate test*:", r)
        self.assertNotIn("gate ui*:", r)

    def test_ui_research_only_owes_nothing_and_cannot_edit(self):
        self.prompt("explain how the dashboard layout works")
        self.assertEqual(self.state()["cls"]["mutating"], False)
        self.assertEqual(self.task("report").count("*:"), 0)
        self.assertFalse(self.hook("Stop", {}))  # nothing changed -> no completion gates owed

    def test_ui_change_request_blocks_edits_until_executing(self):
        self.prompt("make the button blue")
        self.assertEqual(self.decision("Edit", {"file_path": str(self.root / "styles.css")}), "deny")


if __name__ == "__main__":
    unittest.main()
