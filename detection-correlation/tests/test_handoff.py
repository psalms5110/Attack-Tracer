"""Pure contract tests for DET-002 -> Correlation -> Incident reason handoff."""

from __future__ import annotations

from datetime import datetime, timezone
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "detection-correlation"))
sys.path.insert(0, str(ROOT / "backend"))

from detection_engine.correlation import correlate_det002
from detection_engine.handoff import prepare_incident_reason
from detection_engine.rules import detect_det002


class HandoffContractTests(unittest.TestCase):
    def setUp(self):
        self.nginx = self._event("evt_n", "nginx", "2026-11-04T01:00:00Z")
        self.suricata = self._event(
            "evt_s", "suricata", "2026-11-04T01:00:00.211Z"
        )
        self.nginx_detection = detect_det002(
            self.nginx, detected_at=datetime(2026, 11, 4, tzinfo=timezone.utc)
        )
        self.suricata_detection = detect_det002(
            self.suricata, detected_at=datetime(2026, 11, 4, tzinfo=timezone.utc)
        )
        self.assertIsNotNone(self.nginx_detection)
        self.assertIsNotNone(self.suricata_detection)
        candidates = correlate_det002(
            [self.nginx], [self.suricata],
            [self.nginx_detection], [self.suricata_detection],
        )
        self.assertEqual(len(candidates), 1)
        self.candidate = candidates[0]
        self.event_ids = ["evt_n", "evt_s"]
        self.detection_ids = [
            self.nginx_detection["detection_id"],
            self.suricata_detection["detection_id"],
        ]

    @staticmethod
    def _event(event_id, source_type, timestamp):
        return {
            "schema_version": "0.1.0",
            "event_id": event_id,
            "timestamp": timestamp,
            "source_type": source_type,
            "event_category": "web",
            "event_action": "http_request",
            "src_ip": "192.0.2.10",
            "http": {
                "method": "GET",
                "url_path": "/vulnerabilities/sqli/?id=1%27",
                "status_code": 200,
            },
        }

    def prepare(self, candidate=None, **overrides):
        args = {
            "incident_event_ids": self.event_ids,
            "incident_detection_ids": self.detection_ids,
        }
        args.update(overrides)
        return prepare_incident_reason(
            self.candidate if candidate is None else candidate, **args
        )

    def test_real_detector_and_correlator_output_maps_to_exact_reason_fields(self):
        reason = self.prepare()
        self.assertEqual(set(reason), {"reason_id", "description", "event_ids"})
        self.assertEqual(reason["event_ids"], self.event_ids)
        self.assertEqual(reason["reason_id"], self.candidate["reason_id"])
        self.assertTrue(reason["description"].startswith("[inferred] "))
        self.assertIn(self.candidate["description"], reason["description"])
        self.assertNotIn("matching_criteria", reason)
        self.assertNotIn("evidence_kind", reason)
        self.assertNotIn("limitations", reason)

    def test_does_not_modify_original_candidate_or_its_event_ids(self):
        previous = copy.deepcopy(self.candidate)
        reason = self.prepare()
        reason["event_ids"].append("evt_extra")
        self.assertEqual(self.candidate, previous)

    def test_rejects_unverified_or_observed_relation(self):
        for key, value in (
            ("evidence_kind", "observed"),
            ("relation_type", "confirmed_attack"),
            ("reason_version", "999"),
        ):
            with self.subTest(key=key):
                item = dict(self.candidate, **{key: value})
                with self.assertRaisesRegex(ValueError, "unsupported"):
                    self.prepare(item)

    def test_rejects_missing_incident_event_reference(self):
        with self.assertRaisesRegex(ValueError, "outside the Incident"):
            self.prepare(incident_event_ids=["evt_n"])

    def test_rejects_missing_incident_detection_reference(self):
        with self.assertRaisesRegex(ValueError, "outside the Incident"):
            self.prepare(incident_detection_ids=[self.detection_ids[0]])

    def test_rejects_tampered_reason_id(self):
        item = dict(self.candidate, reason_id="corr_wrong")
        with self.assertRaisesRegex(ValueError, "does not match"):
            self.prepare(item)

    def test_rejects_duplicate_members(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.prepare(incident_event_ids=self.event_ids * 2)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.prepare(incident_detection_ids=self.detection_ids * 2)

    def test_rejects_duplicate_candidate_references(self):
        for name in ("event_ids", "detection_ids"):
            with self.subTest(name=name):
                item = dict(self.candidate)
                item[name] = [self.candidate[name][0]] * 2
                with self.assertRaisesRegex(ValueError, "duplicate"):
                    self.prepare(item)

    def test_rejects_nonstring_and_missing_candidate_fields(self):
        invalid = dict(self.candidate, event_ids=[["evt_n"], "evt_s"])
        with self.assertRaisesRegex(ValueError, "candidate.event_ids"):
            self.prepare(invalid)
        invalid = dict(self.candidate, description="")
        with self.assertRaisesRegex(ValueError, "candidate.description"):
            self.prepare(invalid)
        with self.assertRaises(TypeError):
            self.prepare([])

    def test_det002_is_already_backend_detection_contract_shape(self):
        expected = {
            "schema_version", "detection_id", "rule_id", "rule_version",
            "detected_at", "detection_type", "severity", "confidence",
            "reason", "event_ids", "matched_fields", "assessment",
        }
        self.assertEqual(set(self.nginx_detection), expected)
        self.assertEqual(self.nginx_detection["confidence"], None)
        self.assertEqual(self.nginx_detection["assessment"], "suspicious_activity")

    def test_detection_is_accepted_by_backend_repository_validator(self):
        try:
            from app.repositories.result_repository import PostgresDetectionRepository
        except ImportError as exc:
            self.skipTest(f"Requires Backend dependencies: {exc.name}")
        self.assertEqual(
            PostgresDetectionRepository._validate_detection(self.nginx_detection),
            ["evt_n"],
        )
        PostgresDetectionRepository._parse_utc_timestamp(
            self.nginx_detection["detected_at"], "detected_at"
        )

    def test_reason_is_accepted_by_backend_incident_validator_and_schema(self):
        reason = self.prepare()
        incident = {
            "schema_version": "0.1.0",
            "incident_id": "inc_synthetic_candidate_001",
            "title": "Synthetic cross-source review candidate",
            "status": "candidate",
            "start_time": "2026-11-04T01:00:00Z",
            "end_time": "2026-11-04T01:00:00.211Z",
            "severity": None,
            "confidence": None,
            "event_ids": list(self.event_ids),
            "detection_ids": list(self.detection_ids),
            "correlation_reasons": [reason],
        }
        try:
            from jsonschema import Draft202012Validator
        except ImportError:
            self.skipTest("Requires jsonschema for Incident contract verification")
        schema_path = ROOT / "docs/specs/schemas/incident.schema.json"
        if not schema_path.is_file():
            self.skipTest("Requires full repository Incident JSON Schema")
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        Draft202012Validator(schema).validate(incident)
        try:
            from app.repositories.result_repository import PostgresIncidentRepository
        except ImportError as exc:
            self.skipTest(f"Requires Backend dependencies: {exc.name}")
        actual_events, actual_detections, actual_reasons = (
            PostgresIncidentRepository._validate_incident(incident)
        )
        self.assertEqual(actual_events, self.event_ids)
        self.assertEqual(actual_detections, self.detection_ids)
        self.assertEqual(actual_reasons, [reason])


if __name__ == "__main__":
    unittest.main()
