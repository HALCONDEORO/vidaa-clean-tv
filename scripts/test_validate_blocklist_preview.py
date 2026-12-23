#!/usr/bin/env python3
"""Offline tests for validate_blocklist.py --candidate (synthetic names only)."""

import contextlib
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validate_blocklist


class CandidatePreviewTests(unittest.TestCase):
    def run_cli(self, content, *args, upstream=None):
        """Run the CLI in-process with sockets disabled; return (code, out, err)."""
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "list.txt")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(content)
            argv = ["validate_blocklist.py", path, *args]
            if upstream is not None:
                up = os.path.join(tmp, "upstream.txt")
                with open(up, "w", encoding="utf-8") as fh:
                    fh.write(upstream)
                argv += ["--upstream", up]
            out, err, code = io.StringIO(), io.StringIO(), 0
            with mock.patch.object(sys, "argv", argv), \
                    mock.patch("socket.socket", side_effect=AssertionError("network")), \
                    mock.patch("socket.getaddrinfo", side_effect=AssertionError("DNS")), \
                    contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                try:
                    validate_blocklist.main()
                except SystemExit as exc:
                    code = exc.code
            with open(path, encoding="utf-8") as fh:
                self.assertEqual(fh.read(), content, "list was modified")
            self.assertEqual(sorted(os.listdir(tmp)),
                             ["list.txt"] + (["upstream.txt"] if upstream is not None else []))
        return code, out.getvalue(), err.getvalue()

    def preview(self, content, *hosts, **kwargs):
        args = [a for host in hosts for a in ("--candidate", host)]
        code, out, err = self.run_cli(content, *args, **kwargs)
        self.assertEqual((code, err), (0, ""))
        lines = out.splitlines()
        self.assertTrue(lines[0].startswith("OK "))
        self.assertIn("not policy/allowlist evaluation, not a DNS observation", lines[1])
        return [line.strip() for line in lines[2:]]

    def test_exact_parent_and_unmatched_in_input_order(self):
        self.assertEqual(
            self.preview("! note\n||example.com^\n||ads.example.net^\n",
                         "a.b.example.com", "example.com", "example.net",
                         "notexample.com"),
            ["a.b.example.com: parent (line 2: ||example.com^)",
             "example.com: exact (line 2: ||example.com^)",
             "example.net: unmatched",
             "notexample.com: unmatched"])

    def test_plain_host_is_exact_only(self):
        self.assertEqual(
            self.preview("example.com\n", "example.com", "app.example.com"),
            ["example.com: exact (line 1: example.com)",
             "app.example.com: unmatched"])

    def test_case_insensitive_and_repeats_reported_once(self):
        self.assertEqual(
            self.preview("||Example.COM^\n", "APP.example.com", "app.EXAMPLE.com"),
            ["app.example.com: parent (line 1: ||Example.COM^)"])

    def test_matcher_reports_all_evidence_closest_first(self):
        rules = [(1, "||example.com^", "example.com"),
                 (2, "||b.example.com^", "b.example.com"),
                 (3, "a.b.example.com", "a.b.example.com")]
        self.assertEqual(
            [m[:2] for m in validate_blocklist.match_candidate("a.b.example.com", rules)],
            [("exact", 3), ("parent", 2), ("parent", 1)])

    def test_upstream_rules_are_not_part_of_the_preview(self):
        self.assertEqual(
            self.preview("||example.com^\n", "app.example.net",
                         upstream="||example.net^\n"),
            ["app.example.net: unmatched"])

    def test_invalid_candidates_rejected(self):
        for bad in ("", "localhost", "||example.com^", "*.example.com",
                    "https://example.com", "example.com:443", "example.com.",
                    "192.0.2.1", " example.com", "example.com\n"):
            with self.subTest(bad=bad):
                code, out, err = self.run_cli(
                    "||example.com^\n", "--candidate", "example.com",
                    "--candidate", bad)
                self.assertEqual((code, out), (2, ""))
                self.assertIn("not a valid hostname", err)

    def test_unsupported_or_invalid_list_gives_no_preview(self):
        for bad in ("||*.example.com^", "@@||example.com^",
                    "||example.com^$client=tv", "||example.com^$important",
                    "/example/", "0.0.0.0 example.com",
                    "||example.com^\n||app.example.com^"):
            with self.subTest(bad=bad):
                code, out, err = self.run_cli(
                    bad + "\n||example.net^\n", "--candidate", "app.example.net")
                self.assertEqual((code, out), (1, ""))
                self.assertIn("ERROR line", err)

    def test_without_candidates_output_is_unchanged(self):
        code, out, err = self.run_cli("||example.com^\n")
        self.assertEqual((code, err), (0, ""))
        self.assertRegex(out, r"\AOK .*: 1 rules valid\n\Z")


if __name__ == "__main__":
    unittest.main()
