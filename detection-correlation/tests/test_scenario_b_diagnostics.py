"""Synthetic diagnostics regression: no real evidence or database writes."""
import contextlib
import copy
from dataclasses import asdict
import io
import json
from pathlib import Path
import tempfile
import unittest

from detection_engine.scenario_b import _composition_blockers
from detection_engine.scenario_b_diagnostics import diagnose_reviewed_run, main
from detection_engine.scenario_b_replay import verify_reviewed_report
from detection_engine.scenario_b_runner import analyze_reviewed_run
import test_scenario_b as fixture


class ScenarioBDiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.sample = fixture.ScenarioBTests()
        self.sample.setUp()
        self.events = self.sample.events
        self.review = dict(verified_run=self.sample.manifest,
                           identity=asdict(self.sample.identity),
                           endpoint=asdict(self.sample.endpoint),
                           web_host_links=[self.sample.wh],
                           host_outbound_links=[self.sample.ho])

    def snapshots(self, events, review):
        report = analyze_reviewed_run(events, review, detected_at=fixture.BASE)
        return report, verify_reviewed_report(events, review, report)

    def diagnose(self, events=None, review=None):
        events = self.events if events is None else events
        review = self.review if review is None else review
        report, receipt = self.snapshots(events, review)
        return diagnose_reviewed_run(events, review, report, receipt)

    def test_complete_private_and_deterministic(self):
        report, receipt = self.snapshots(self.events, self.review)
        before = copy.deepcopy((self.events, self.review, report, receipt))
        result = diagnose_reviewed_run(self.events, self.review, report, receipt)
        self.assertEqual(result["status"], "candidate_preview")
        self.assertEqual(result["blockers"], [])
        self.assertEqual(set(result["stage_candidate_counts"].values()), {1})
        self.assertFalse(result["capture_completeness_verified"])
        self.assertFalse(result["external_review_authenticated"])
        self.assertFalse(result["database_written"])
        for marker in ("PRIVATE-", "synthetic-private", "192.0.2.", "web_s",
                       "sha256", "detected_at"):
            self.assertNotIn(marker, json.dumps(result))
        self.assertEqual((self.events, self.review, report, receipt), before)
        self.assertEqual(self.diagnose(list(reversed(self.events))), result)

    def test_missing_review_links_withhold_full_candidate(self):
        review = dict(self.review, web_host_links=[], host_outbound_links=[])
        result = self.diagnose(review=review)
        self.assertEqual(result["status"], "no_complete_candidate")
        self.assertEqual(result["detection_counts"]["DET-003"], 1)
        self.assertEqual(result["stage_candidate_counts"]["CORR-RECON-WEB"], 1)
        self.assertEqual(result["blockers"], [
            {"stage": "CORR-WEB-HOST", "code": "no_emitted_candidate"},
            {"stage": "CORR-HOST-OUTBOUND", "code": "no_emitted_candidate"},
        ])

    def test_missing_host_observation_not_negative_ground_truth(self):
        events = [e for e in self.events if e["event_id"] != self.sample.h["event_id"]]
        review = dict(self.review, web_host_links=[], host_outbound_links=[],
                      verified_run=dict(self.sample.manifest,
                                        event_ids=[e["event_id"] for e in events]))
        result = self.diagnose(events, review)
        self.assertEqual(result["source_counts"]["auditd"], 0)
        self.assertEqual(result["detection_counts"]["DET-003"], 0)
        self.assertEqual(result["status"], "no_complete_candidate")
        self.assertFalse(result["capture_completeness_verified"])

    def test_competing_review_and_disconnected_anchor(self):
        h = dict(self.sample.h, event_id="other_host", timestamp=fixture.stamp(111))
        events = self.events + [h]
        review = dict(self.review, verified_run=dict(self.sample.manifest,
                                                    event_ids=[e["event_id"] for e in events]))
        competing = dict(review, web_host_links=[self.sample.wh, self.sample.web_link(self.sample.s, h)])
        result = self.diagnose(events, competing)
        self.assertEqual(result["review_link_counts"]["CORR-WEB-HOST"], 2)
        self.assertEqual(result["stage_candidate_counts"]["CORR-WEB-HOST"], 0)
        self.assertIn({"stage": "CORR-WEB-HOST", "code": "no_emitted_candidate"},
                      result["blockers"])
        disconnected = dict(review, host_outbound_links=[self.sample.out_link(h, self.sample.f)])
        result = self.diagnose(events, disconnected)
        self.assertEqual(set(result["stage_candidate_counts"].values()), {1})
        self.assertEqual(result["blockers"], [
            {"stage": "WEB-HOST/OUTBOUND", "code": "disconnected_anchor"}])
        self.assertEqual(result["status"], "no_complete_candidate")

    def test_multiple_emitted_candidates_not_arbitrarily_selected(self):
        self.assertEqual(_composition_blockers(([{}, {}], [{}], [])), [
            {"stage": "CORR-RECON-WEB", "code": "multiple_emitted_candidates"},
            {"stage": "CORR-HOST-OUTBOUND", "code": "no_emitted_candidate"},
        ])

    def test_invalid_input_and_tampered_receipt_are_not_negative_reports(self):
        report, receipt = self.snapshots(self.events, self.review)
        for bad in (None, dict(receipt, events_sha256="0" * 64)):
            with self.assertRaises(ValueError):
                diagnose_reviewed_run(self.events, self.review, report, bad)
        with self.assertRaises(ValueError):
            diagnose_reviewed_run(self.events[:-1], self.review, report, receipt)
        with self.assertRaises(ValueError):
            diagnose_reviewed_run(self.events, self.review,
                                  dict(report, status="no_complete_candidate"), receipt)

    def test_cli(self):
        report, receipt = self.snapshots(self.events, self.review)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            args = []
            for name, value in (("events", self.events), ("review", self.review),
                                ("report", report), ("receipt", receipt)):
                path = root / (name + ".json")
                path.write_text("".join(json.dumps(e) + "\n" for e in value)
                                if name == "events" else json.dumps(value), encoding="utf-8")
                args += ["--" + name, str(path)]
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(args), 0)
            self.assertEqual(json.loads(out.getvalue()), self.diagnose())
            (root / "receipt.json").write_text("PRIVATE-INVALID", encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                self.assertEqual(main(args), 2)
            self.assertEqual(out.getvalue(), "")
            self.assertNotIn("PRIVATE-", err.getvalue())


if __name__ == "__main__":
    unittest.main()
