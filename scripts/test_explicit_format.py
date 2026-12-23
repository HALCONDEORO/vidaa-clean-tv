"""Synthetic-only regression tests for explicit --format selection."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import classify_dns_log as m

SCRIPTS = Path(m.__file__).resolve().parent
HOST = "private-label.example.com"
CLIENT = "192.0.2.50"
STAMP = "2026-11-23T12:00:00Z"
EXPLICIT = ("adguard", "adguard-jsonl", "pihole-ftl", "dnsmasq")


class ExplicitFormatTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.logs = {
            "adguard": self.write("export.json", json.dumps({"data": [
                {"question": {"name": HOST}, "client": CLIENT,
                 "reason": "FilteredBlackList", "time": STAMP}]})),
            "adguard-jsonl": self.write("native.json", json.dumps(
                {"QH": HOST, "IP": CLIENT, "T": STAMP,
                 "Result": {"IsFiltered": True}}) + "\n"),
            "dnsmasq": self.write(
                "dnsmasq.log",
                "Nov 23 12:00:00 dnsmasq[1]: query[A] %s from %s\n"
                "Nov 23 12:00:00 dnsmasq[1]: forwarded %s to 192.0.2.1\n"
                % (HOST, CLIENT, HOST)),
            "plain": self.write("plain.txt", HOST + "\n"),
            "pihole-ftl": str(self.dir / "ftl.db"),
        }
        conn = sqlite3.connect(self.logs["pihole-ftl"])
        conn.execute("CREATE TABLE queries (domain, client, status, timestamp)")
        # 1795435200 is 2026-11-23T12:00:00Z; status 1 is a gravity block.
        conn.execute("INSERT INTO queries VALUES (?, ?, 1, 1795435200)", (HOST, CLIENT))
        conn.commit()
        conn.close()

    def write(self, name, text):
        path = self.dir / name
        path.write_text(text, encoding="utf-8")
        return str(path)

    def run_script(self, script, *args):
        return subprocess.run([sys.executable, str(SCRIPTS / script), *args],
                              capture_output=True, text=True, check=False)

    def assert_safe_failure(self, result):
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertTrue(result.stderr.strip())
        for private in (HOST, CLIENT, str(self.dir), "Traceback"):
            self.assertNotIn(private, result.stderr)

    def test_each_format_reads_its_own_input(self):
        for name in EXPLICIT:
            with self.subTest(format=name):
                rows = list(m.iter_queries_timed(self.logs[name], name))
                stamp = None if name == "dnsmasq" else m.parse_timestamp(STAMP)
                self.assertEqual(rows, [(HOST, CLIENT, name != "dnsmasq", stamp)])
                if name != "adguard-jsonl":
                    self.assertEqual(list(m.iter_queries_timed(self.logs[name])), rows)
                result = self.run_script("classify_dns_log.py", self.logs[name],
                                         "--format", name, "--rules")
                self.assertEqual((result.returncode, result.stdout),
                                 (0, "||%s^\n" % HOST), result.stderr)

    def test_every_mismatch_fails_without_private_values(self):
        for name in EXPLICIT:
            for kind, path in self.logs.items():
                if kind == name:
                    continue
                with self.subTest(format=name, input=kind):
                    with self.assertRaises(ValueError):
                        list(m.iter_queries_timed(path, name))
                    self.assert_safe_failure(self.run_script(
                        "classify_dns_log.py", path, "--format", name))

    def test_malformed_json_never_falls_back_to_lines(self):
        for text in ('{"data": [\n%s\n' % HOST, '{"data": {}}', "[]", "null", "",
                     '{"data": ' + "[" * 100000):
            with self.subTest(text=text[:20]):
                path = self.write("broken.json", text)
                with self.assertRaisesRegex(ValueError, "--format adguard"):
                    list(m.iter_queries(path, "adguard"))

    def test_valid_empty_export_is_not_a_mismatch(self):
        path = self.write("empty.json", '{"data": []}')
        self.assertEqual(list(m.iter_queries(path, "adguard")), [])

    def test_dnsmasq_ignores_bare_hostnames_but_auto_keeps_them(self):
        path = self.write("mixed.log", "bare.example.com\nquery[A] %s from %s\n"
                          % (HOST, CLIENT))
        self.assertEqual(list(m.iter_queries(path, "dnsmasq")), [(HOST, CLIENT, False)])
        self.assertEqual(list(m.iter_queries(path)),
                         [("bare.example.com", "", False), (HOST, CLIENT, False)])

    def test_dnsmasq_does_not_interpret_embedded_json_strings(self):
        path = self.write("wrapped.json", json.dumps({"data": [], "note":
                          "query[A] %s from %s" % (HOST, CLIENT)}))
        with self.assertRaisesRegex(ValueError, "it is JSON"):
            list(m.iter_queries_timed(path, "dnsmasq"))

    def test_auto_keeps_plain_hostnames(self):
        self.assertEqual(list(m.iter_queries(self.logs["plain"])), [(HOST, "", False)])

    def test_unknown_names_rejected_before_opening_the_file(self):
        for name in ("bad", "plain", "AdGuard", "", None):
            with self.subTest(format=name):
                with self.assertRaisesRegex(ValueError, "Unknown input format"):
                    list(m.iter_queries(str(self.dir / "missing"), name))
        self.assert_safe_failure(self.run_script(
            "classify_dns_log.py", self.logs["plain"], "--format", "bad"))

    def test_missing_file_reports_a_path_problem(self):
        for name in EXPLICIT:
            with self.subTest(format=name):
                result = self.run_script("classify_dns_log.py", str(self.dir / "missing"),
                                         "--format", name)
                self.assert_safe_failure(result)
                self.assertIn("Cannot read a local input file", result.stderr)

    def test_session_pack_honours_the_selection(self):
        out = self.dir / "report.html"
        for name in EXPLICIT + ("bad",):
            with self.subTest(format=name):
                self.assert_safe_failure(self.run_script(
                    "build_session_pack.py", self.logs["plain"], "-o", str(out),
                    "--format", name))
                self.assertFalse(out.exists())
        for name in EXPLICIT:
            with self.subTest(format=name, input="matching"):
                result = self.run_script("build_session_pack.py", self.logs[name],
                                         "-o", str(out), "--format", name)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(out.exists())
                out.unlink()


if __name__ == "__main__":
    unittest.main()
