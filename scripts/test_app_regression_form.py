"""Offline, stdlib-only checks for the app regression issue form.

This is a check of the simple layout the form uses, not a general YAML parser.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORM = ROOT / ".github" / "ISSUE_TEMPLATE" / "app-regression.yml"
DOC = ROOT / "docs" / "08-app-compatibility.md"
FORM_URL = (
    "https://github.com/HALCONDEORO/vidaa-clean-tv/issues/new?template=" + FORM.name
)
REQUIRED_FIELDS = [
    "app", "model", "firmware", "region", "test_date", "filtering",
    "action", "before", "after_change", "after_rollback", "privacy",
]


class AppRegressionFormTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = FORM.read_text(encoding="utf-8")
        cls.header, body = cls.text.split("\nbody:\n", 1)
        cls.blocks = re.split(r"^  - type: ", body, flags=re.M)[1:]
        cls.fields = {}
        for block in cls.blocks:
            match = re.search(r"^    id: (\S+)$", block, re.M)
            if match:
                cls.fields[match.group(1)] = block

    def test_top_level_keys_add_no_labels_or_automation(self):
        keys = re.findall(r"^([a-z]+):", self.text, re.M)
        self.assertEqual(keys, ["name", "description", "title", "body"])

    def test_block_types_and_unique_labels(self):
        types = [block.splitlines()[0] for block in self.blocks]
        self.assertLessEqual(
            set(types), {"markdown", "input", "textarea", "checkboxes"}
        )
        labels = re.findall(r"^      label: (.+)$", self.text, re.M)
        self.assertEqual(len(labels), len(self.blocks) - 1)
        self.assertEqual(len(labels), len(set(labels)))

    def test_privacy_warning_comes_first(self):
        self.assertTrue(self.blocks[0].startswith("markdown\n"))
        warning = self.blocks[0].lower()
        for term in ("raw dns", "account details", "serial", "ip or mac",
                     "screenshots", "redacted"):
            self.assertIn(term, warning)

    def test_every_field_is_present_and_required(self):
        self.assertEqual(list(self.fields), REQUIRED_FIELDS)
        self.assertEqual(len(self.fields), len(self.blocks) - 1)
        for name, block in self.fields.items():
            with self.subTest(field=name):
                indent = " " * (10 if name == "privacy" else 6)
                self.assertRegex(block, rf"(?m)^{indent}required: true$")

    def test_unknown_and_untested_are_accepted_answers(self):
        self.assertIn('"revision unknown"', self.fields["filtering"])
        for name in ("before", "after_change", "after_rollback"):
            with self.subTest(field=name):
                self.assertIn('"untested"', self.fields[name])
                self.assertIn("same action", self.fields[name])

    def test_compatibility_page_links_to_this_form(self):
        self.assertIn(f"]({FORM_URL})", DOC.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
