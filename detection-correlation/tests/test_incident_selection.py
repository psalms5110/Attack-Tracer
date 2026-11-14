"""Synthetic, offline regression tests for candidate selection."""
import copy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "detection-correlation"))
from detection_engine.incident_selection import select_incident_candidates


def candidate(iid, events, detections, reason_id, refs):
    return {
        "schema_version": "0.1.0", "incident_id": iid,
        "title": "Synthetic review candidate", "status": "candidate",
        "start_time": "2026-11-14T00:00:00Z",
        "end_time": "2026-11-14T00:01:00Z",
        "severity": None, "confidence": None,
        "event_ids": events, "detection_ids": detections,
        "correlation_reasons": [{
            "reason_id": reason_id,
            "description": "[inferred] synthetic match",
            "event_ids": refs,
        }],
    }


class CandidateSelectionTests(unittest.TestCase):
    def setUp(self):
        self.http = candidate("inc_http", ["web_n", "web_s"], ["det_n", "det_s"], "corr_http", ["web_n", "web_s"])
        self.integrated = candidate(
            "inc_recon", ["flow_1", "flow_2", "flow_3", "flow_4", "web_s", "web_n"],
            ["det_recon", "det_s", "det_n"], "corr_recon",
            ["flow_1", "flow_2", "flow_3", "flow_4", "web_s"],
        )
        self.integrated["correlation_reasons"].append(copy.deepcopy(self.http["correlation_reasons"][0]))

    def test_exact_containment_prefers_integrated(self):
        self.assertEqual([v["incident_id"] for v in select_incident_candidates([self.http], [self.integrated])], ["inc_recon"])

    def test_http_only_is_kept_without_integrated(self):
        self.assertEqual(select_incident_candidates([self.http], []), [self.http])

    def test_disjoint_candidates_are_retained(self):
        other = candidate("inc_other", ["a", "b"], ["x"], "corr_other", ["a", "b"])
        self.assertEqual(len(select_incident_candidates([self.http], [other])), 2)

    def test_shared_event_without_exact_reason_fails_closed(self):
        bad = copy.deepcopy(self.integrated)
        bad["correlation_reasons"][-1]["description"] = "altered"
        with self.assertRaisesRegex(ValueError, "without exact containment"):
            select_incident_candidates([self.http], [bad])

    def test_missing_detection_reference_fails_closed(self):
        bad = copy.deepcopy(self.integrated)
        bad["detection_ids"].remove("det_n")
        with self.assertRaisesRegex(ValueError, "without exact containment"):
            select_incident_candidates([self.http], [bad])

    def test_duplicate_incident_ids_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate Incident"):
            select_incident_candidates([self.http, self.http], [])

    def test_overlapping_integrated_candidates_are_rejected(self):
        bad = copy.deepcopy(self.integrated)
        bad["incident_id"] = "inc_recon_2"
        with self.assertRaisesRegex(ValueError, "overlapping integrated"):
            select_incident_candidates([], [self.integrated, bad])

    def test_inputs_are_not_mutated_and_order_is_stable(self):
        before = copy.deepcopy([self.http, self.integrated])
        first = select_incident_candidates([self.http], [self.integrated])
        second = select_incident_candidates([copy.deepcopy(self.http)], [copy.deepcopy(self.integrated)])
        self.assertEqual(first, second)
        self.assertEqual([self.http, self.integrated], before)


if __name__ == "__main__":
    unittest.main()
