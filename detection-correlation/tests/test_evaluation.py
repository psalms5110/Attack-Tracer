"""Synthetic-only evaluation checks; never a real-world accuracy claim."""
from __future__ import annotations

import copy
from datetime import timedelta
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from detection_engine.evaluation import evaluate_binary_cases
from detection_engine.recon_web import correlate_recon_web
import test_recon_web as recon_fixtures


def case(case_id: str, actual: bool, predicted: bool) -> dict[str, object]:
    return {
        "case_id": case_id,
        "actual_positive": actual,
        "predicted_positive": predicted,
    }


class BinaryEvaluationTests(unittest.TestCase):
    def test_binary_confusion_matrix_and_rates(self):
        summary = evaluate_binary_cases([
            case("tp", True, True),
            case("fp", False, True),
            case("tn-1", False, False),
            case("tn-2", False, False),
            case("fn", True, False),
        ])
        self.assertEqual(summary["case_count"], 5)
        self.assertEqual(summary["true_positive"], 1)
        self.assertEqual(summary["false_positive"], 1)
        self.assertEqual(summary["true_negative"], 2)
        self.assertEqual(summary["false_negative"], 1)
        self.assertEqual(summary["precision"], 0.5)
        self.assertEqual(summary["recall"], 0.5)
        self.assertEqual(summary["f1_score"], 0.5)
        self.assertAlmostEqual(summary["false_positive_rate"], 1 / 3)
        self.assertEqual(summary["false_negative_rate"], 0.5)

    def test_missing_denominators_are_not_reported_as_perfect_scores(self):
        only_negative = evaluate_binary_cases([case("no-positive", False, False)])
        self.assertIsNone(only_negative["precision"])
        self.assertIsNone(only_negative["recall"])
        self.assertIsNone(only_negative["f1_score"])
        self.assertEqual(only_negative["false_positive_rate"], 0.0)
        self.assertIsNone(only_negative["false_negative_rate"])

        never_predicted = evaluate_binary_cases([case("missed", True, False)])
        self.assertIsNone(never_predicted["precision"])
        self.assertEqual(never_predicted["recall"], 0.0)
        self.assertIsNone(never_predicted["f1_score"])

    def test_every_positive_and_negative_decision_is_classified(self):
        only_positive = evaluate_binary_cases([case("positive", True, True)])
        self.assertEqual(only_positive["precision"], 1.0)
        self.assertEqual(only_positive["recall"], 1.0)
        self.assertEqual(only_positive["f1_score"], 1.0)
        self.assertIsNone(only_positive["false_positive_rate"])
        self.assertEqual(only_positive["false_negative_rate"], 0.0)

    def test_invalid_cases_fail_closed_without_echoing_values(self):
        invalid_batches = [
            [],
            "not a list",
            [case("same", True, True), case("same", False, False)],
            [case("", True, True)],
            [case("  ", True, True)],
            [{**case("unknown", True, True), "raw_event": "do-not-log"}],
            [{"case_id": "missing", "actual_positive": True}],
            [case("not-bool", 1, False)],
            [case("not-bool", True, "false")],
            [None],
        ]
        for batch in invalid_batches:
            with self.subTest(batch=str(type(batch))):
                with self.assertRaises(ValueError) as raised:
                    evaluate_binary_cases(batch)
                self.assertNotIn("do-not-log", str(raised.exception))

    def test_output_is_aggregated_and_input_unchanged(self):
        cases = [case("private-review-reference", True, True)]
        original = copy.deepcopy(cases)
        summary = evaluate_binary_cases(cases)
        self.assertEqual(cases, original)
        self.assertNotIn("private-review-reference", str(summary))

    def test_synthetic_correlation_gate_case_matrix(self):
        fixture = recon_fixtures.CorrelationGateTests(
            "test_positive_evidence_gated_candidate"
        )
        fixture.setUp()

        def prediction(events, manifest=fixture.manifest):
            return bool(correlate_recon_web(
                events, fixture.detections, verified_run=manifest
            ))

        # Illustrative labels are assigned by this test, NOT established by
        # the logs, verified-run flags, or Detection Engine.
        regular = copy.deepcopy(fixture.events)
        other_source = copy.deepcopy(fixture.events)
        other_source[-1]["src_ip"] = "192.0.2.99"
        before_recon = copy.deepcopy(fixture.events)
        before_recon[-1]["timestamp"] = (
            recon_fixtures.BASE + timedelta(seconds=1)
        ).isoformat().replace("+00:00", "Z")
        delayed_related = copy.deepcopy(fixture.events)
        delayed_related[-1]["timestamp"] = (
            recon_fixtures.BASE + timedelta(seconds=2001)
        ).isoformat().replace("+00:00", "Z")

        labels = [
            case("synthetic-related-in-window", True, prediction(regular)),
            # Intentionally identical observables but external benign label:
            # a permitted administrative check is not actionable intrusion.
            case("synthetic-authorized-lookalike", False, prediction(regular)),
            case("synthetic-unrelated-source", False, prediction(other_source)),
            case("synthetic-web-before-recon", False, prediction(before_recon)),
            # Illustrates a possible missed externally-associated case
            # beyond the conservative 1800-second time window.
            case("synthetic-related-after-window", True, prediction(delayed_related)),
        ]
        summary = evaluate_binary_cases(labels)
        self.assertEqual((
            summary["true_positive"],
            summary["false_positive"],
            summary["true_negative"],
            summary["false_negative"],
        ), (1, 1, 2, 1))
        self.assertEqual(summary["precision"], 0.5)
        self.assertEqual(summary["recall"], 0.5)
        # These toy rates intentionally demonstrate limitations; they MUST
        # NOT be cited as measured Lab accuracy.
        self.assertEqual(
            correlate_recon_web(regular, fixture.detections, verified_run=None), []
        )


if __name__ == "__main__":
    unittest.main()
