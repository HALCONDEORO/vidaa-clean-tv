"""Synthetic-only tests for pseudonymizing native AdGuard Home JSONL."""
import contextlib
import io
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

import redact_dns_log as r


def row(domain, filtered=None, **extra):
    result = {"Rules": [{"Text": "SECRET-RULE"}]}
    if filtered is not None:
        result["IsFiltered"] = filtered
    return {"QH": domain, "IP": "192.0.2.77", "T": "2026-11-23T12:00:00.123456789Z",
            "QT": "SECRET-TYPE", "CID": "SECRET-CLIENT", "Answer": "SECRET-ANSWER",
            "Upstream": "SECRET-UPSTREAM", "Result": result, **extra}


def encode(*rows):
    return "\n".join(json.dumps(x, ensure_ascii=False) for x in rows).encode("utf-8")


class NativeRedactionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.source = self.dir / "querylog.json"
        self.output = self.dir / "share.json"

    def run_cli(self, content, *args, output=None):
        """Return (exit code, combined stdout and stderr)."""
        self.source.write_bytes(content)
        text = io.StringIO()
        code = 0
        argv = ["redact_dns_log.py", str(self.source), "-o", str(output or self.output), *args]
        with patch("sys.argv", argv), contextlib.redirect_stdout(text), \
                contextlib.redirect_stderr(text):
            try:
                r.main()
            except SystemExit as exc:
                code = exc.code
        return code, text.getvalue()

    def native(self, content, **kwargs):
        return self.run_cli(content, "--format", "adguard-jsonl", **kwargs)

    def test_minimal_schema_order_equivalence_and_filtered_bits(self):
        content = encode(row("SECRET-tv.example.com", True), row("other.example.net"),
                         row("secret-TV.example.com.", False),
                         row("other.example.net", True, Note="SECRET-ñ-日本"))
        code, text = self.native(b"\xef\xbb\xbf" + content + b"\n\n")
        self.assertEqual(code, 0, text)
        # Exact equality proves no metadata field survives.
        self.assertEqual(json.loads(self.output.read_text(encoding="utf-8")), {"data": [
            {"question": {"name": "domain-000001.invalid"}, "reason": "Filtered"},
            {"question": {"name": "domain-000002.invalid"}, "reason": "NotFiltered"},
            {"question": {"name": "domain-000001.invalid"}, "reason": "NotFiltered"},
            {"question": {"name": "domain-000002.invalid"}, "reason": "Filtered"}]})
        for private in ("secret", "192.0.2.77", "example"):
            self.assertNotIn(private, text.lower())
        self.assertEqual(self.source.read_bytes(), b"\xef\xbb\xbf" + content + b"\n\n")
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(self.output.stat().st_mode), 0o600)

    def test_malformed_input_is_atomic_and_undisclosed(self):
        good = encode(row("secret-good.example.com", True)) + b"\n"
        bad = {
            "truncated": encode(row("secret-bad.example.com"))[:-9],
            "invalid UTF-8": good.replace(b"SECRET-ANSWER", b"SECRET-\xff\xfe"),
            "UTF-16": encode(row("secret-bad.example.com")).decode().encode("utf-16"),
            "duplicate key": b'{"QH": "secret-a.example.com", ' + good.strip()[1:],
            "not an object": b'["secret-bad.example.com"]',
            "bad domain": encode(row("secret-bad..example.com")),
            "non-ASCII domain": encode(row("secret-ñ.example.com")),
            "bad filtered type": encode(row("secret-bad.example.com", "SECRET")),
            "bad result": encode(row("secret-bad.example.com", Result=None)),
            "bad time": encode(row("secret-bad.example.com", T="SECRET-TIME")),
            "deep nesting": b"[" * 200000,
        }
        for label, content in bad.items():
            for previous in (None, "previous"):
                with self.subTest(label=label, previous=previous):
                    self.output.unlink(missing_ok=True)
                    if previous:
                        self.output.write_text(previous)
                    code, text = self.native(good + content)
                    self.assertEqual(code, 1)
                    self.assertEqual(self.output.exists(), bool(previous))
                    if previous:
                        self.assertEqual(self.output.read_text(), previous)
                    self.assertEqual(text, "Cannot sanitize export. Check --format, input structure "
                                           "and local paths; no input values are shown.\n")
                    self.assertFalse(list(self.dir.glob("*.tmp")))

    def test_formats_are_explicit_and_never_guessed(self):
        export = json.dumps({"data": [{"question": {"name": "secret.example.com"}}]}).encode()
        for content, args in ((encode(row("secret.example.com")), ()),
                              (export, ("--format", "adguard-jsonl"))):
            with self.subTest(args=args):
                code, text = self.run_cli(content, *args)
                self.assertEqual(code, 1)
                self.assertNotIn("secret", text)
                self.assertFalse(self.output.exists())

    def test_native_original_cannot_be_overwritten(self):
        content = encode(row("secret.example.com"))
        self.assertEqual(self.native(content, output=self.source)[0], 1)
        self.assertEqual(self.source.read_bytes(), content)


if __name__ == "__main__":
    unittest.main()
