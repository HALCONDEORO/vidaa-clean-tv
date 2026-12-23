"""Offline test: the documented synthetic examples produce the documented output."""
from pathlib import Path
import html
import re
import shlex
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PAGES = ("docs/06-offline-example.md", "docs/06-offline-example.es.md")
# A command block, optional prose (never another heading or fence), its output.
EXAMPLE = re.compile(r"```sh\npython3 (.+)\n```\n(?:(?!```|#).*\n)*```text\n((?:(?!```).*\n)*)```")
REPORT = "session-pack-example.html"


def rows(pattern, text):
    return [tuple(cell.strip() for cell in row) for row in re.findall(pattern, text)]


class OfflineExampleTest(unittest.TestCase):
    def test_documented_commands_and_report(self):
        for page in PAGES:
            text = (ROOT / page).read_text(encoding="utf-8")
            examples = EXAMPLE.findall(text)
            self.assertEqual(5, len(examples), page)
            with tempfile.TemporaryDirectory() as directory:
                report = Path(directory) / REPORT
                for command, expected in examples:
                    with self.subTest(page=page, command=command):
                        args = [str(report) if arg == REPORT else arg
                                for arg in shlex.split(command)]
                        result = subprocess.run([sys.executable] + args, cwd=ROOT,
                                                capture_output=True, text=True)
                        self.assertEqual(0, result.returncode, result.stderr)
                        self.assertEqual(expected, result.stdout)
                built = html.unescape(report.read_text(encoding="utf-8"))
            # First and last cells: the Spanish table adds a translation between.
            documented = rows(r"(?m)^\| ([^|]+) \|(?:[^|\n]+\|)? ([^|]+) \|$", text)[1:]
            summary = re.search(r"<table><thead><tr><th>Metric</th>.*?<tbody>(.*?)</tbody></table>", built, re.S)
            self.assertIsNotNone(summary, page)
            actual = rows(r'<tr><td>([^<]+)</td><td class="num">([^<]+)</td></tr>', summary.group(1))
            self.assertEqual(5, len(actual))
            self.assertEqual(actual, documented, page)
            self.assertIn("No domain is named in this report.", built)
            self.assertNotIn("example.", built)
            self.assertNotIn("192.0.2.", built)

    def test_windows_command_matches(self):
        for page in PAGES:
            text = (ROOT / page).read_text(encoding="utf-8")
            command = re.search(r"```bat\npy (.+)\n```", text).group(1)
            self.assertIn("```sh\npython3 " + command + "\n```", text, page)


if __name__ == "__main__":
    unittest.main()
