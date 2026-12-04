"""Synthetic exact-opportunity matching regressions."""
import contextlib
import copy
from dataclasses import asdict
import io
import json
from pathlib import Path
import tempfile
import unittest

from detection_engine.scenario_b_runner import analyze_reviewed_run
from detection_engine.scenario_b_replay import verify_reviewed_report
from detection_engine.scenario_b_prediction import evaluate_reviewed_opportunities, main
import test_scenario_b as fixture


class PredictionMatchingTests(unittest.TestCase):
    def setUp(self):
        sample = fixture.ScenarioBTests()
        sample.setUp()
        self.sample = sample
        self.events = sample.events
        self.review = dict(verified_run=sample.manifest, identity=asdict(sample.identity),
                           endpoint=asdict(sample.endpoint), web_host_links=[sample.wh],
                           host_outbound_links=[sample.ho], http_candidate=sample.http)
        self.report = analyze_reviewed_run(self.events, self.review, detected_at=fixture.BASE)
        self.receipt = verify_reviewed_report(self.events, self.review, self.report)

    def row(self, target, refs, actual=True, case_id="opaque"):
        return dict(target=target, case_id=case_id, status="evaluated", event_ids=refs,
                    reviewer="PRIVATE-REVIEWER", actual_positive=actual,
                    ground_truth_basis="PRIVATE-INDEPENDENT-LABEL")

    def labels(self, rows):
        return dict(schema_version="1.0", dataset_kind="synthetic",
                    run_id=self.review["verified_run"]["run_id"],
                    events_sha256=self.receipt["events_sha256"], cases=rows)

    def run_eval(self, rows):
        return evaluate_reviewed_opportunities(self.events, self.review, self.report,
                                               self.receipt, self.labels(rows))

    def all_rows(self):
        recon = next(d["event_ids"] for d in self.report["detections"] if d["rule_id"] == "DET-001")
        h, f, w = self.sample.h["event_id"], self.sample.f["event_id"], self.sample.s["event_id"]
        return [self.row("DET-001", recon), self.row("DET-002", [w]),
                self.row("DET-002", ["web_n"], case_id="other"),
                self.row("DET-003", [h]), self.row("DET-004", [f]),
                self.row("CORR-RECON-WEB", recon + [w]),
                self.row("CORR-WEB-HOST", [w, h]),
                self.row("CORR-HOST-OUTBOUND", [h, f]),
                self.row("SCENARIO-B-COMPLETE", [e["event_id"] for e in self.events])]

    def test_all_targets_and_private_output(self):
        rows = self.all_rows()
        before = copy.deepcopy((self.events, self.review, self.report, self.receipt, rows))
        result = self.run_eval(rows)
        self.assertEqual(result["evaluation"]["evaluated_cases"], 9)
        for target, coverage in result["prediction_coverage"].items():
            self.assertEqual(coverage["unmatched"], 0)
            self.assertEqual(result["evaluation"]["targets"][target]["metrics"]["recall"], 1.0)
        self.assertNotIn("PRIVATE-", json.dumps(result))
        self.assertNotIn("opaque", json.dumps(result))
        self.assertFalse(result["ground_truth_authenticated"])
        self.assertEqual(before, (self.events, self.review, self.report, self.receipt, rows))

    def test_missing_coverage_withholds_metrics(self):
        row = self.row("DET-002", ["web_s"], actual=False)
        result = self.run_eval([row])
        self.assertEqual(result["prediction_coverage"]["DET-002"]["unmatched"], 1)
        self.assertIsNone(result["evaluation"]["targets"]["DET-002"]["metrics"])

    def test_independent_false_and_excluded_labels(self):
        benign = fixture.web("benign_web", "suricata", 130)
        benign["http"]["url_path"] = "/vulnerabilities/sqli/?id=1"
        rows = self.all_rows()
        self.events = self.events + [benign]
        self.review["verified_run"] = dict(self.review["verified_run"],
                                           event_ids=[e["event_id"] for e in self.events])
        self.report = analyze_reviewed_run(self.events, self.review, detected_at=fixture.BASE)
        self.receipt = verify_reviewed_report(self.events, self.review, self.report)
        rows[1]["actual_positive"] = False
        rows.append(self.row("DET-002", ["benign_web"], False, "negative"))
        result = self.run_eval(rows)
        self.assertEqual(result["evaluation"]["targets"]["DET-002"]["metrics"]["false_positive"], 1)
        self.assertEqual(result["evaluation"]["targets"]["DET-002"]["metrics"]["true_negative"], 1)
        rows[1].pop("actual_positive")
        rows[1].pop("ground_truth_basis")
        rows[1].update(status="excluded", reason="missing_evidence")
        result = self.run_eval(rows)
        self.assertEqual(result["prediction_coverage"]["DET-002"]["matched_excluded"], 1)
        self.assertEqual(result["evaluation"]["targets"]["DET-002"]["excluded_cases"], 1)

    def test_partial_report_still_matches_independent_relationships(self):
        self.review["host_outbound_links"] = []
        self.report = analyze_reviewed_run(self.events, self.review, detected_at=fixture.BASE)
        self.receipt = verify_reviewed_report(self.events, self.review, self.report)
        result = self.run_eval(self.all_rows())
        targets = result["evaluation"]["targets"]
        self.assertEqual(targets["CORR-WEB-HOST"]["metrics"]["recall"], 1.0)
        self.assertEqual(targets["SCENARIO-B-COMPLETE"]["metrics"]["false_negative"], 1)
        self.assertEqual(targets["CORR-HOST-OUTBOUND"]["metrics"]["false_negative"], 1)

    def test_reject_wrong_snapshot_duplicates_and_injected_prediction(self):
        row = self.all_rows()[0]
        for rows in ([row, dict(row, case_id="other")],
                     [dict(row, event_ids=["unknown"])],
                     [dict(row, predicted_positive=True)],
                     [self.row("DET-002", [self.sample.h["event_id"]], False)]):
            with self.assertRaises(ValueError):
                self.run_eval(rows)
        for labels in (dict(self.labels([row]), run_id="wrong"),
                       dict(self.labels([row]), events_sha256="0" * 64)):
            with self.assertRaises(ValueError):
                evaluate_reviewed_opportunities(self.events, self.review, self.report,
                                                self.receipt, labels)

    def test_invalid_review_text_rejected(self):
        for field in ("reviewer", "ground_truth_basis"):
            for bad in ("", " ", " padded ", "bad\x00text", "\ud800", 7):
                with self.subTest(field=field, value=repr(bad)):
                    row = dict(self.all_rows()[0], **{field: bad})
                    with self.assertRaises(ValueError):
                        self.run_eval([row])

    def test_unicode_review_text_accepted_without_disclosure(self):
        row = dict(self.all_rows()[0], reviewer="검토자", ground_truth_basis="독립 근거")
        result = self.run_eval([row])
        self.assertEqual(result["evaluation"]["evaluated_cases"], 1)
        self.assertFalse(result["ground_truth_authenticated"])
        self.assertNotIn("검토자", json.dumps(result, ensure_ascii=False))
        self.assertNotIn("독립 근거", json.dumps(result, ensure_ascii=False))

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            args = []
            for name, value in (("events", self.events), ("review", self.review),
                                ("report", self.report), ("receipt", self.receipt),
                                ("labels", self.labels(self.all_rows()))):
                path = root / (name + ".json")
                path.write_text("".join(json.dumps(e) + "\n" for e in value)
                                if name == "events" else json.dumps(value), encoding="utf-8")
                args.extend(["--" + name, str(path)])
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(args), 0)
            self.assertEqual(json.loads(out.getvalue()), self.run_eval(self.all_rows()))
            (root / "labels.json").write_text("PRIVATE-INVALID", encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                self.assertEqual(main(args), 2)
            self.assertEqual(out.getvalue(), "")
            self.assertNotIn("PRIVATE-", err.getvalue())


if __name__ == "__main__":
    unittest.main()
