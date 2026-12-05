"""Synthetic replay receipt regressions; not real Lab results."""
import contextlib
import copy
from dataclasses import asdict
import io
import json
from pathlib import Path
import tempfile
import unittest

from detection_engine.scenario_b_runner import analyze_reviewed_run
from detection_engine.scenario_b_replay import main, verify_reviewed_report
import test_scenario_b as fixture


class ScenarioBReplayTests(unittest.TestCase):
    def setUp(self):
        sample = fixture.ScenarioBTests()
        sample.setUp()
        self.events = sample.events
        self.review = dict(verified_run=sample.manifest, identity=asdict(sample.identity),
                           endpoint=asdict(sample.endpoint), web_host_links=[sample.wh],
                           host_outbound_links=[sample.ho], http_candidate=sample.http)
        self.report = analyze_reviewed_run(self.events, self.review, detected_at=fixture.BASE)

    def test_complete_receipt_and_order_independence(self):
        before = copy.deepcopy((self.events, self.review, self.report))
        receipt = verify_reviewed_report(self.events, self.review, self.report)
        self.assertEqual(receipt["event_count"], 8)
        self.assertEqual(sum(receipt["source_counts"].values()), 8)
        self.assertEqual(receipt["candidate"], {
            "event_count": 8, "detection_count": 5, "reason_count": 4,
            "node_count": 9, "edge_count": 11, "observed_edge_count": 8,
            "inferred_edge_count": 3,
        })
        self.assertTrue(receipt["replay_verified"])
        self.assertFalse(receipt["database_written"])
        self.assertFalse(receipt["external_review_authenticated"])
        self.assertEqual(receipt, verify_reviewed_report(
            list(reversed(self.events)), self.review, self.report, expected_receipt=receipt))
        self.assertEqual(before, (self.events, self.review, self.report))
        self.assertNotIn("PRIVATE-", json.dumps(receipt))
        for key in ("events_sha256", "review_sha256", "report_sha256"):
            self.assertRegex(receipt[key], r"^[0-9a-f]{64}$")

    def test_incomplete_preview_not_normal_or_error(self):
        review = dict(self.review, web_host_links=[])
        report = analyze_reviewed_run(self.events, review, detected_at=fixture.BASE)
        receipt = verify_reviewed_report(self.events, review, report)
        self.assertEqual(receipt["status"], "no_complete_candidate")
        self.assertIsNone(receipt["candidate"])
        self.assertEqual(sum(receipt["detection_counts"].values()), 5)

    def test_reject_changed_report_and_receipt(self):
        receipt = verify_reviewed_report(self.events, self.review, self.report)
        for report in (dict(self.report, event_count=9),
                       dict(self.report, database_written=0),
                       dict(self.report, invented=True)):
            with self.assertRaises(ValueError):
                verify_reviewed_report(self.events, self.review, report)
        with self.assertRaises(ValueError):
            verify_reviewed_report(self.events, self.review, self.report,
                                   expected_receipt=dict(receipt, events_sha256="0" * 64))
        with self.assertRaises(ValueError):
            verify_reviewed_report(self.events[:-1], self.review, self.report)

    def test_cli_receipt_and_invalid_input_no_private_echo(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            events = root / "PRIVATE-events.jsonl"
            events.write_text("".join(json.dumps(e) + "\n" for e in self.events), encoding="utf-8")
            review, report = root / "review.json", root / "preview.json"
            review.write_text(json.dumps(self.review), encoding="utf-8")
            report.write_text(json.dumps(self.report), encoding="utf-8")
            args = ["--events", str(events), "--review", str(review), "--report", str(report)]
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(main(args), 0)
            self.assertEqual(json.loads(output.getvalue()),
                             verify_reviewed_report(self.events, self.review, self.report))
            saved = root / "receipt.json"
            saved.write_text(output.getvalue(), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(args + ["--expected-receipt", str(saved)]), 0)
            for invalid in ("null", '{"x":1,"x":2}', '{"private":"PRIVATE-BAD"}'):
                saved.write_text(invalid, encoding="utf-8")
                stdout, stderr = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                    self.assertEqual(main(args + ["--expected-receipt", str(saved)]), 2)
                self.assertEqual(stdout.getvalue(), "")
                self.assertNotIn("PRIVATE-", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
