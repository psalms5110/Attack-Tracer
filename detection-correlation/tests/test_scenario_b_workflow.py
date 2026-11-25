"""Synthetic offline workflow regression; no shared DB or real evidence."""
import contextlib
import copy
import io
import json
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

from detection_engine import scenario_b_replay, scenario_b_workflow

from detection_engine.scenario_b_workflow import build_run_package, main
from detection_engine.scenario_b_diagnostics import diagnose_reviewed_run
from detection_engine.scenario_b_prediction import evaluate_reviewed_opportunities
import test_scenario_b_prediction as fixture
from test_scenario_b import BASE


class ScenarioBWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.sample = fixture.PredictionMatchingTests()
        self.sample.setUp()
        self.events, self.review = self.sample.events, self.sample.review
        self.labels = self.sample.labels(self.sample.all_rows())

    def initial(self, events=None, review=None):
        return build_run_package(self.events if events is None else events,
                                 self.review if review is None else review, detected_at=BASE)

    def test_initial_package_preserves_existing_outputs(self):
        before = copy.deepcopy((self.events, self.review))
        result = self.initial()
        self.assertEqual(result["report"], self.sample.report)
        self.assertEqual(result["receipt"], self.sample.receipt)
        self.assertEqual(result["diagnostics"], diagnose_reviewed_run(
            self.events, self.review, self.sample.report, self.sample.receipt))
        self.assertEqual(result["receipt_scope"], "current_execution")
        self.assertEqual(result["evaluation_status"], "not_requested")
        self.assertIsNone(result["evaluation"])
        self.assertFalse(result["database_written"])
        self.assertEqual((self.events, self.review), before)
        self.assertEqual(result, self.initial(list(reversed(self.events))))

    def test_preserved_baseline_and_independent_evaluation(self):
        previous = self.initial()
        before = copy.deepcopy((previous, self.labels))
        result = build_run_package(self.events, self.review, previous=previous, labels=self.labels)
        self.assertEqual(result["receipt_scope"], "provided_baseline_matched")
        self.assertEqual(result["receipt"], previous["receipt"])
        self.assertEqual(result["evaluation_status"], "evaluated")
        self.assertEqual(result["evaluation"], evaluate_reviewed_opportunities(
            self.events, self.review, previous["report"], previous["receipt"], self.labels))
        self.assertEqual((previous, self.labels), before)
        self.assertFalse(result["evaluation"]["ground_truth_authenticated"])

    def test_same_call_replay_budget_and_exact_output(self):
        # Count real calls, not mocked successful verification.
        with patch.object(scenario_b_workflow, "analyze_reviewed_run",
                          wraps=scenario_b_workflow.analyze_reviewed_run) as initial_analysis, \
             patch.object(scenario_b_replay, "analyze_reviewed_run",
                          wraps=scenario_b_replay.analyze_reviewed_run) as replay_analysis:
            initial = self.initial()
            self.assertEqual(initial_analysis.call_count, 1)
            self.assertEqual(replay_analysis.call_count, 1)
            replay_analysis.reset_mock()
            replayed = build_run_package(self.events, self.review, previous=initial)
            self.assertEqual(initial_analysis.call_count, 1)
            self.assertEqual(replay_analysis.call_count, 1)
            replay_analysis.reset_mock()
            evaluated = build_run_package(self.events, self.review, previous=initial,
                                          labels=self.labels)
            self.assertEqual(initial_analysis.call_count, 1)
            self.assertEqual(replay_analysis.call_count, 1)
        self.assertEqual(replayed["report"], initial["report"])
        self.assertEqual(replayed["receipt"], initial["receipt"])
        self.assertEqual(evaluated["diagnostics"], diagnose_reviewed_run(
            self.events, self.review, initial["report"], initial["receipt"]))
        self.assertEqual(evaluated["evaluation"], evaluate_reviewed_opportunities(
            self.events, self.review, initial["report"], initial["receipt"], self.labels))

    def test_standalone_consumers_still_replay_and_reject_tampering(self):
        initial = self.initial()
        with patch.object(scenario_b_replay, "analyze_reviewed_run",
                          wraps=scenario_b_replay.analyze_reviewed_run) as replay:
            diagnose_reviewed_run(self.events, self.review, initial["report"], initial["receipt"])
            evaluate_reviewed_opportunities(self.events, self.review, initial["report"],
                                            initial["receipt"], self.labels)
            self.assertEqual(replay.call_count, 2)
        changed = copy.deepcopy(self.review)
        changed["verified_run"]["verification_ref"] = "different-private-reference"
        for fn, extra in ((diagnose_reviewed_run, ()),
                          (evaluate_reviewed_opportunities, (self.labels,))):
            with self.subTest(consumer=fn.__name__), self.assertRaises(ValueError):
                fn(self.events, changed, initial["report"], initial["receipt"], *extra)

    def test_failed_replay_never_reaches_internal_consumers(self):
        previous = self.initial()
        previous["receipt"]["events_sha256"] = "0" * 64
        with patch.object(scenario_b_workflow, "_diagnose_verified_run") as diagnostic, \
             patch.object(scenario_b_workflow, "_evaluate_verified_opportunities") as evaluation:
            with self.assertRaises(ValueError):
                build_run_package(self.events, self.review, previous=previous, labels=self.labels)
            diagnostic.assert_not_called()
            evaluation.assert_not_called()

    def test_partial_candidate_and_unmatched_coverage(self):
        partial = dict(self.review, host_outbound_links=[])
        initial = self.initial(review=partial)
        self.assertEqual(initial["report"]["status"], "no_complete_candidate")
        self.assertIsNone(initial["report"]["unpersisted_storage_handoff"])
        self.assertTrue(initial["diagnostics"]["blockers"])
        result = build_run_package(self.events, partial, previous=initial, labels=self.labels)
        self.assertEqual(result["evaluation"]["evaluation"]["targets"]
                         ["SCENARIO-B-COMPLETE"]["metrics"]["false_negative"], 1)
        labels = dict(self.labels, cases=self.labels["cases"][:1])
        result = build_run_package(self.events, self.review, previous=self.initial(), labels=labels)
        self.assertIsNone(result["evaluation"]["evaluation"]["targets"]["DET-002"]["metrics"])

    def test_invalid_baseline_labels_and_timestamp_fail_closed(self):
        previous = self.initial()
        for kwargs in (
            {"labels": self.labels},
            {"previous": previous, "detected_at": BASE},
            {"previous": dict(previous, receipt=None)},
            {"previous": dict(previous, receipt=dict(previous["receipt"], events_sha256="0" * 64))},
            {"previous": dict(previous, report=dict(previous["report"], event_count=0))},
            {"previous": previous, "labels": dict(self.labels, events_sha256="0" * 64)},
        ):
            with self.subTest(fields=list(kwargs)), self.assertRaises(ValueError):
                build_run_package(self.events, self.review, **kwargs)
        review = copy.deepcopy(self.review)
        review["verified_run"]["verification_ref"] = "changed-reference"
        with self.assertRaises(ValueError):
            build_run_package(self.events, review, previous=previous)

    def test_previous_diagnostic_is_recomputed_not_trusted(self):
        previous = self.initial()
        previous["diagnostics"] = {"untrusted": True}
        previous["evaluation"] = {"untrusted": True}
        result = build_run_package(self.events, self.review, previous=previous)
        self.assertNotIn("untrusted", result["diagnostics"])
        self.assertIsNone(result["evaluation"])

    def test_cli_private_publish_replay_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            events = root / "events.jsonl"
            events.write_text("".join(json.dumps(e) + "\n" for e in self.events), encoding="utf-8")
            review, labels = root / "review.json", root / "labels.json"
            review.write_text(json.dumps(self.review), encoding="utf-8")
            labels.write_text(json.dumps(self.labels), encoding="utf-8")
            initial, evaluated = root / "initial.json", root / "evaluated.json"
            common = ["--events", str(events), "--review", str(review)]
            args = common + ["--output", str(initial), "--detected-at",
                             BASE.isoformat().replace("+00:00", "Z")]
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(args), 0)
            self.assertEqual(json.loads(initial.read_text()), self.initial())
            self.assertEqual(stat.S_IMODE(initial.stat().st_mode), 0o600)
            for marker in ("PRIVATE-", "sha256", "web_s", str(root)):
                self.assertNotIn(marker, out.getvalue())
            saved = initial.read_bytes()
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main(args), 2)
            self.assertEqual(initial.read_bytes(), saved)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(common + ["--previous", str(initial), "--labels", str(labels),
                                                "--output", str(evaluated)]), 0)
            self.assertEqual(json.loads(evaluated.read_text())["evaluation_status"], "evaluated")
            self.assertEqual(stat.S_IMODE(evaluated.stat().st_mode), 0o600)
            self.assertEqual(initial.read_bytes(), saved)
            invalid = root / "invalid.json"
            labels.write_text("null", encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                self.assertEqual(main(common + ["--previous", str(initial), "--labels", str(labels),
                                                "--output", str(invalid)]), 2)
            self.assertFalse(invalid.exists())
            self.assertEqual(out.getvalue(), "")
            self.assertNotIn(str(root), err.getvalue())


if __name__ == "__main__":
    unittest.main()
