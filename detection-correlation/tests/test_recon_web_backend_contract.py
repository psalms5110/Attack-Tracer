"""Synthetic Detection -> Backend handoff tests for the Recon-Web candidate.

This exercises the actual producer and Backend validators without a database,
AWS access, private evidence, or a claim of attack causality. The verified-run
fixture here is synthetic and must not be confused with operator attestation.
"""
from __future__ import annotations

import copy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "detection-correlation"))
sys.path.insert(0, str(ROOT / "detection-correlation" / "tests"))

from app.repositories.result_repository import (
    PostgresDetectionRepository,
    PostgresIncidentRepository,
)
from detection_engine.provenance_roundtrip import verify_loaded_incident_provenance
import test_incident_integration as fixtures


class ReconWebBackendContractTests(unittest.TestCase):
    def setUp(self):
        # Reuse the producer's real synthetic Rule/Correlation test fixture,
        # rather than constructing a hand-picked Backend-shaped Incident.
        self.scenario = fixtures.IncidentPathIntegrationTests(
            "test_combined_candidate_contains_six_events_three_detections_two_reasons"
        )
        self.scenario.setUp()

    def test_det001_and_det002_outputs_pass_backend_detection_validation(self):
        for detection in self.scenario.detections:
            with self.subTest(rule_id=detection["rule_id"],
                              detection_id=detection["detection_id"]):
                refs = PostgresDetectionRepository._validate_detection(detection)
                self.assertEqual(refs, detection["event_ids"])
                self.assertTrue(set(refs).issubset(
                    {event["event_id"] for event in self.scenario.events}
                ))

    def test_recon_only_incident_passes_backend_validation(self):
        result = self.scenario.build(http_candidate=None)
        incident = result["incident"]
        event_ids, detection_ids, reasons = (
            PostgresIncidentRepository._validate_incident(incident)
        )
        self.assertEqual(len(event_ids), 5)
        self.assertEqual(len(detection_ids), 2)
        self.assertEqual(len(reasons), 1)
        self.assertEqual(incident["status"], "candidate")
        self.assertIsNone(incident["severity"])
        self.assertIsNone(incident["confidence"])
        self.assertTrue(verify_loaded_incident_provenance(
            incident, result["unpersisted_provenance_record"]
        ))

    def test_combined_incident_passes_backend_validation(self):
        result = self.scenario.build()
        incident = result["incident"]
        event_ids, detection_ids, reasons = (
            PostgresIncidentRepository._validate_incident(incident)
        )
        self.assertEqual(len(event_ids), 6)
        self.assertEqual(len(detection_ids), 3)
        self.assertEqual(len(reasons), 2)
        self.assertEqual(set(event_ids), {event["event_id"] for event in self.scenario.events})
        self.assertEqual(set(detection_ids), {
            detection["detection_id"] for detection in self.scenario.detections
        })
        for reason in reasons:
            self.assertTrue(set(reason["event_ids"]).issubset(set(event_ids)))

    def test_provenance_survives_backend_style_sorted_references(self):
        result = self.scenario.build()
        incident = copy.deepcopy(result["incident"])
        # Backend's get_by_id() sorts relationship IDs on readback.
        incident["event_ids"].sort()
        incident["detection_ids"].sort()
        incident["correlation_reasons"].sort(key=lambda r: r["reason_id"])
        for reason in incident["correlation_reasons"]:
            reason["event_ids"].sort()
        self.assertTrue(verify_loaded_incident_provenance(
            incident, result["unpersisted_provenance_record"]
        ))

    def test_modified_backend_reason_fails_provenance_verification(self):
        result = self.scenario.build()
        incident = copy.deepcopy(result["incident"])
        matching_id = result["unpersisted_provenance_record"]["reason_id"]
        reason = next(r for r in incident["correlation_reasons"]
                      if r["reason_id"] == matching_id)
        reason["description"] = "[inferred] altered after reconstruction"
        with self.assertRaises(ValueError):
            verify_loaded_incident_provenance(
                incident, result["unpersisted_provenance_record"]
            )

    def test_unpersisted_provenance_cannot_be_added_to_incident_record(self):
        result = self.scenario.build()
        invalid = dict(result["incident"])
        invalid["unpersisted_provenance_record"] = result["unpersisted_provenance_record"]
        with self.assertRaisesRegex(ValueError, "Invalid Incident fields"):
            PostgresIncidentRepository._validate_incident(invalid)


if __name__ == "__main__":
    unittest.main()
