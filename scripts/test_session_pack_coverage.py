"""Coverage notes in the session pack. All inputs are synthetic."""
import json
from pathlib import Path
import re
import tempfile
import unittest

import build_session_pack as pack

SHORT = ["2026-10-01T09:05:11Z", "2026-10-01T09:20:12Z", "2026-10-01T09:47:13Z"]
LONG = ["2026-09-01T07:01:21Z", "2026-09-02T18:31:22Z", "2026-09-03T06:41:23Z"]


class TestCoverageNotes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def write(self, name, times):
        entries = []
        for stamp in times:
            entry = {"question": {"name": "private-name.example.org."},
                     "client": "192.0.2.77", "reason": "NotFilteredNotFound"}
            if stamp is not None:
                entry["time"] = stamp
            entries.append(entry)
        path = self.dir / name
        path.write_text(json.dumps({"data": entries}), encoding="utf-8")
        return path

    def build(self, after, before=None):
        out = self.dir / "report.html"
        argv = [str(self.write("after.json", after)), "-o", str(out), "--date", "2026-11-24"]
        if before is not None:
            argv += ["--before", str(self.write("before.json", before))]
        pack.main(argv)
        report = out.read_text(encoding="utf-8")
        self.assert_private(report, after + (before or []))
        return report

    def assert_private(self, report, times):
        for value in ("private-name", "192.0.2"):
            self.assertNotIn(value, report)
        for stamp in filter(None, times):
            self.assertNotIn(stamp[:10], report)
            self.assertNotIn(stamp[11:16] or stamp, report)
        # No clock times and no rates, in any form.
        self.assertIsNone(re.search(r"\b\d{1,2}:\d{2}\b", report))
        self.assertNotRegex(report, r"(?i)per[ -]hour|/\s?h(our)?\b")

    def assert_row(self, report, label, *values):
        self.assertIn("<tr><td>{}</td>{}</tr>".format(label, "".join(
            '<td class="num">{}</td>'.format(v) for v in values)), report)

    def assert_span(self, report, *values):
        self.assert_row(report, "Observed record span (approximate)", *values)

    def test_single_log(self):
        report = self.build(SHORT)
        self.assert_row(report, "Timestamped records", "3 of 3")
        self.assert_span(report, "Under 1 hour")
        self.assertIn("not elapsed session time", report)
        for absent in ("Unequal windows", "Partial coverage", "Missing window",
                       "Windows cannot be compared", "similar length"):
            self.assertNotIn(absent, report)

    def test_unequal_windows_visible_in_both_directions(self):
        report = self.build(SHORT, LONG)
        self.assert_span(report, "1 to 3 days", "Under 1 hour")
        self.assertIn("Unequal windows: the earlier log", report)
        report = self.build(LONG, SHORT)
        self.assert_span(report, "Under 1 hour", "1 to 3 days")
        self.assertIn("Unequal windows: the current log", report)

    def test_unequal_windows_inside_one_band(self):
        report = self.build(SHORT, SHORT[:2])
        self.assert_span(report, "Under 1 hour", "Under 1 hour")
        self.assertIn("Unequal windows: the current log", report)

    def test_similar_windows_do_not_claim_equivalence(self):
        report = self.build(SHORT, [t.replace("2026-10", "2026-09") for t in SHORT])
        self.assertIn("similar length", report)
        self.assertIn("does not show equal session time", report)
        self.assertNotIn("Unequal windows", report)

    def test_partial_timestamps(self):
        report = self.build(SHORT + [None, "not-a-date"], SHORT)
        self.assert_row(report, "Timestamped records", "3 of 3", "3 of 5")
        self.assertIn("Partial coverage: some records in the current log", report)
        self.assertNotIn("not-a-date", report)

    def test_untimed_log(self):
        report = self.build(SHORT, [None, None])
        self.assert_row(report, "Timestamped records", "0 of 2", "3 of 3")
        self.assert_span(report, "Unknown (no timestamps)", "Under 1 hour")
        self.assertIn("Missing window: the earlier log", report)
        self.assertIn("Windows cannot be compared", report)

    def test_plain_text_log(self):
        log, out = self.dir / "plain.txt", self.dir / "plain.html"
        log.write_text("private-name.example.org\n", encoding="utf-8")
        pack.main([str(log), "-o", str(out), "--date", "2026-11-24"])
        report = out.read_text(encoding="utf-8")
        self.assert_row(report, "Timestamped records", "0 of 1")
        self.assertIn("Missing window: the log", report)

    def test_one_entry_or_one_instant_has_no_span(self):
        for times in (SHORT[:1], SHORT[:1] * 3):
            with self.subTest(count=len(times)):
                report = self.build(times, SHORT)
                self.assert_span(report, "Under 1 hour",
                                 "Not meaningful (fewer than two distinct times)")
                self.assertIn("Windows cannot be compared", report)

    def test_record_order_does_not_matter(self):
        expected = self.build(LONG, SHORT)
        self.assertEqual(self.build(LONG[::-1], SHORT[::-1]), expected)
        self.assertEqual(self.build([LONG[1], LONG[2], LONG[0]], SHORT), expected)

    def test_band_boundaries(self):
        for seconds, label in ((3599, "Under 1 hour"), (3600, "1 to 6 hours"),
                               (6 * 3600, "6 to 24 hours"), (86400, "1 to 3 days"),
                               (3 * 86400, "3 to 7 days"), (7 * 86400, "1 to 4 weeks"),
                               (28 * 86400, "4 weeks or more")):
            with self.subTest(seconds=seconds):
                self.assertEqual(pack._span_text({"timed": 2, "span_seconds": seconds}), label)

    def test_summary_keeps_no_endpoints(self):
        stats = pack.summarize(str(self.write("log.json", LONG)), "auto", {}, [])
        self.assertEqual(stats["timed"], 3)
        self.assertNotIn("2026", repr(stats))
        self.assertNotIn("datetime", repr(stats))


class ClientCoverageIntegration(unittest.TestCase):
    def test_window_does_not_include_unselected_devices(self):
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            rows = [
                ("tv", "2026-01-01T00:00:00Z"),
                ("tv", "2026-01-01T00:30:00Z"),
                ("other", "2026-03-01T00:00:00Z"),
            ]
            path.write_text(json.dumps({"data": [
                {"question": {"name": "app.example.com"}, "client": client, "time": time}
                for client, time in rows
            ]}), encoding="utf-8")
            from build_session_pack import summarize, _span_text
            selected = summarize(path, "auto", {}, [], "tv")
            self.assertEqual(selected["timed"], 2)
            self.assertEqual(_span_text(selected), "Under 1 hour")


if __name__ == "__main__":
    unittest.main()
