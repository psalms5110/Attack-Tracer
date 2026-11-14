"""Synthetic candidate projection tests, not a claim of Lab validation."""
from __future__ import annotations

import copy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "detection-correlation"))

from detection_engine.recon import detect_det001
from detection_engine.rules import detect_det002
from detection_engine.recon_web import correlate_recon_web
from detection_engine.recon_web_handoff import prepare_recon_web_handoff

BASE = datetime(2026, 11, 14, 10, 0, tzinfo=timezone.utc)


def event(eid, seconds, *, port=None, flow_id=None, http=False):
    return {
        "schema_version": "0.1.0", "event_id": eid,
        "timestamp": (BASE + timedelta(seconds=seconds)).isoformat().replace("+00:00", "Z"),
        "source_type": "suricata", "event_category": "web" if http else "network",
        "event_action": "http_request" if http else "flow",
        "host": None, "user": None, "process": None,
        "src_ip": "192.0.2.10", "dst_ip": "192.0.2.20",
        "dst_port": 80 if http else port, "src_port": None,
        "http": {"method": "GET", "url_path": "/vulnerabilities/sqli/?id=1%27", "status_code": 200} if http else None,
        "source_fields": {"proto": "TCP", "flow_id": flow_id} if not http else {},
        "raw_ref": {"source_id": "synthetic-collection", "record_locator": "synthetic#" + eid},
        "raw_event": None,
    }


class ReconWebHandoffTests(unittest.TestCase):
    def setUp(self):
        self.events = [event(f"flow_{i}", 2 * i, port=p, flow_id=i) for i, p in enumerate([22, 80, 443, 8000], 1)]
        self.events.append(event("web_1", 100, http=True))
        self.detections = [
            detect_det001(self.events[:4], detected_at=BASE)[0],
            detect_det002(self.events[-1], detected_at=BASE),
        ]
        self.manifest = {
            "schema_version": "0.1.0", "run_id": "synthetic-001",
            "verification_ref": "private/synthetic", "event_ids": [x["event_id"] for x in self.events],
            "identity_mapping_checked": True, "clock_alignment_checked": True,
        }
        self.candidate = correlate_recon_web(self.events, self.detections, verified_run=self.manifest)[0]
        self.member_events = list(self.candidate["event_ids"])
        self.member_detections = list(self.candidate["detection_ids"])

    def project(self, candidate=None, **changes):
        args = {
            "events": self.events, "detections": self.detections,
            "verified_run": self.manifest, "incident_event_ids": self.member_events,
            "incident_detection_ids": self.member_detections,
        }
        args.update(changes)
        return prepare_recon_web_handoff(self.candidate if candidate is None else candidate, **args)

    def test_projection_is_exact_backend_reason_shape(self):
        result = self.project()
        self.assertEqual(set(result), {"backend_reason", "unpersisted_provenance"})
        reason = result["backend_reason"]
        self.assertEqual(set(reason), {"reason_id", "description", "event_ids"})
        self.assertEqual(reason["event_ids"], self.candidate["event_ids"])
        self.assertEqual(reason["reason_id"], self.candidate["reason_id"])
        self.assertTrue(reason["description"].startswith("[inferred] "))
        self.assertNotIn("evidence_kind", reason)

    def test_provenance_is_explicitly_not_backend_schema(self):
        result = self.project()["unpersisted_provenance"]
        self.assertEqual(set(result), {"reason_id", "reason_version", "relation_type", "evidence_kind", "detection_ids", "matching_criteria", "limitations"})
        self.assertEqual(result["evidence_kind"], "inferred")
        self.assertEqual(result["relation_type"], "candidate_recon_precedes_web")
        self.assertEqual(result["matching_criteria"], self.candidate["matching_criteria"])
        self.assertEqual(result["reason_id"], self.project()["backend_reason"]["reason_id"])

    def test_not_exposing_ip_url_or_private_manifest_reference(self):
        content = json.dumps(self.project())
        for secret in ("192.0.2.10", "192.0.2.20", "id=1%27", "private/synthetic"):
            self.assertNotIn(secret, content)

    def test_immutability_including_nested_criteria(self):
        original = copy.deepcopy([self.candidate, self.events, self.detections, self.manifest])
        result = self.project()
        result["backend_reason"]["event_ids"].append("x")
        result["unpersisted_provenance"]["matching_criteria"]["window_seconds"] = -1
        self.assertEqual([self.candidate, self.events, self.detections, self.manifest], original)

    def test_requires_verified_run(self):
        with self.assertRaisesRegex(ValueError, "verified_run"):
            self.project(verified_run=None)

    def test_false_attestation_does_not_allow_projection(self):
        for flag in ("identity_mapping_checked", "clock_alignment_checked"):
            manifest = dict(self.manifest, **{flag: False})
            with self.subTest(flag=flag), self.assertRaises(ValueError):
                self.project(verified_run=manifest)

    def test_manifest_missing_web_reference_rejects_projection(self):
        manifest = dict(self.manifest, event_ids=self.member_events[:-1])
        with self.assertRaisesRegex(ValueError, "regenerated"):
            self.project(verified_run=manifest)

    def test_missing_event_member_rejected(self):
        with self.assertRaisesRegex(ValueError, "outside Incident"):
            self.project(incident_event_ids=self.member_events[:-1])

    def test_missing_detection_member_rejected(self):
        with self.assertRaisesRegex(ValueError, "outside Incident"):
            self.project(incident_detection_ids=self.member_detections[:1])

    def test_duplicate_and_nonstring_members_rejected(self):
        for kwargs in (dict(incident_event_ids=self.member_events*2),
                       dict(incident_detection_ids=self.member_detections*2),
                       dict(incident_event_ids=["x", ["bad"]])):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.project(**kwargs)

    def test_tampered_candidate_fails_regeneration(self):
        for name, value in (("reason_id", "corr_forged"),
                            ("description", "attack succeeded"),
                            ("evidence_kind", "observed"),
                            ("relation_type", "confirmed_attack")):
            candidate = dict(self.candidate, **{name: value})
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "regenerated"):
                self.project(candidate)

    def test_injected_candidate_field_rejected(self):
        cand = dict(self.candidate, injected="untrusted")
        with self.assertRaisesRegex(ValueError, "regenerated"):
            self.project(cand)

    def test_modified_evidence_fails_regeneration(self):
        events = copy.deepcopy(self.events)
        events[-1]["http"]["url_path"] = "/vulnerabilities/sqli/?id=1"
        with self.assertRaises(ValueError):
            self.project(events=events)

    def test_wrong_time_window_fails_regeneration(self):
        with self.assertRaisesRegex(ValueError, "regenerated"):
            self.project(window_seconds=10)

    def test_unrelated_event_can_belong_to_incident_but_not_reason(self):
        members = self.member_events + ["outside_reason"]
        dets = self.member_detections + ["some_other_det"]
        result = self.project(incident_event_ids=members, incident_detection_ids=dets)
        self.assertNotIn("outside_reason", result["backend_reason"]["event_ids"])

    def test_no_auto_incident_fields_or_persistence(self):
        result = self.project()
        self.assertNotIn("incident_id", result)
        self.assertNotIn("status", result)
        self.assertNotIn("save", result)

    def test_invalid_candidate_type_fails(self):
        with self.assertRaises(TypeError):
            self.project(candidate=[])

    def test_optional_backend_contract_validator(self):
        """Run this against actual Backend and Schema in a full checkout."""
        reason = self.project()["backend_reason"]
        incident = {
            "schema_version": "0.1.0", "incident_id": "inc_synthetic_review",
            "title": "Synthetic inferred Recon-Web review candidate", "status": "candidate",
            "start_time": self.events[0]["timestamp"], "end_time": self.events[-1]["timestamp"],
            "severity": None, "confidence": None,
            "event_ids": list(self.member_events), "detection_ids": list(self.member_detections),
            "correlation_reasons": [reason],
        }
        schema_path = ROOT / "docs/specs/schemas/incident.schema.json"
        try:
            from jsonschema import Draft202012Validator
        except ImportError:
            self.skipTest("jsonschema dependency not installed")
        if not schema_path.is_file():
            self.skipTest("requires full checkout for real Incident schema")
        Draft202012Validator(json.loads(schema_path.read_text(encoding="utf-8"))).validate(incident)
        sys.path.insert(0, str(ROOT / "backend"))
        try:
            from app.repositories.result_repository import PostgresIncidentRepository
        except ImportError:
            self.skipTest("requires Backend SQLAlchemy dependencies")
        e, d, reasons = PostgresIncidentRepository._validate_incident(incident)
        self.assertEqual(e, incident["event_ids"])
        self.assertEqual(d, incident["detection_ids"])
        self.assertEqual(reasons, [reason])

if __name__ == "__main__":
    unittest.main()
