"""Phase 7 initial candidate-only reconstruction: synthetic records, no DB/Lab."""
from __future__ import annotations

import contextlib
import copy
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "detection-correlation"))
sys.path.insert(0, str(ROOT / "backend"))

from detection_engine.correlation import correlate_det002
from detection_engine.incident import main, reconstruct_http_candidate, reconstruct_http_candidates
from detection_engine.rules import detect_det002


class IncidentCandidateTests(unittest.TestCase):
    @staticmethod
    def event(event_id: str, source: str, timestamp: str, path="/vulnerabilities/sqli/?id=1%27") -> dict:
        return {
            "schema_version": "0.1.0", "event_id": event_id,
            "source_type": source, "timestamp": timestamp,
            "event_category": "web", "event_action": "http_request",
            "src_ip": "192.0.2.10",
            "http": {"method": "GET", "url_path": path, "status_code": 200},
        }

    def setUp(self):
        self.n = self.event("evt_n", "nginx", "2026-10-24T17:47:48Z")
        self.s = self.event("evt_s", "suricata", "2026-10-24T17:47:48.211Z")
        dt = datetime(2026, 10, 24, tzinfo=timezone.utc)
        self.nd = detect_det002(self.n, detected_at=dt)
        self.sd = detect_det002(self.s, detected_at=dt)
        self.assertIsNotNone(self.nd)
        self.assertIsNotNone(self.sd)
        self.events = [self.n, self.s]
        self.detections = [self.nd, self.sd]
        self.candidate = correlate_det002([self.n], [self.s], [self.nd], [self.sd])[0]

    def build(self, candidate=None, events=None, detections=None):
        return reconstruct_http_candidate(
            self.candidate if candidate is None else candidate,
            events=self.events if events is None else events,
            detections=self.detections if detections is None else detections,
        )

    def test_one_unambiguous_pair_is_only_candidate_with_null_scores(self):
        incident = self.build()
        self.assertEqual(set(incident), {
            "schema_version", "incident_id", "title", "status", "start_time", "end_time",
            "severity", "confidence", "event_ids", "detection_ids", "correlation_reasons",
        })
        self.assertEqual(incident["status"], "candidate")
        self.assertIsNone(incident["severity"])
        self.assertIsNone(incident["confidence"])
        self.assertEqual(incident["event_ids"], ["evt_n", "evt_s"])
        self.assertEqual(incident["start_time"], self.n["timestamp"])
        self.assertEqual(incident["end_time"], self.s["timestamp"])
        self.assertEqual(len(incident["correlation_reasons"]), 1)
        self.assertTrue(incident["correlation_reasons"][0]["description"].startswith("[inferred]"))
        self.assertEqual(set(incident["correlation_reasons"][0]), {"reason_id", "description", "event_ids"})

    def test_incident_id_and_event_order_are_stable_under_reordering(self):
        normal = self.build()
        reversed_inputs = self.build(events=list(reversed(self.events)), detections=list(reversed(self.detections)))
        self.assertEqual(normal, reversed_inputs)
        self.assertTrue(normal["incident_id"].startswith("inc_"))

    def test_does_not_modify_inputs_or_emit_request_url_or_ip(self):
        before = copy.deepcopy([self.events, self.detections, self.candidate])
        result = self.build()
        self.assertEqual(before, [self.events, self.detections, self.candidate])
        result_text = json.dumps(result)
        self.assertNotIn("192.0.2.10", result_text)
        self.assertNotIn("id=1%27", result_text)

    def test_missing_event_and_detection_fail_closed(self):
        for events, dets in ((self.events[:1], self.detections), (self.events, self.detections[:1])):
            with self.subTest(n_events=len(events), n_detections=len(dets)):
                with self.assertRaisesRegex(ValueError, "missing Event or Detection"):
                    self.build(events=events, detections=dets)

    def test_duplicate_identifiers_fail_closed(self):
        for events, dets in ((self.events + [self.n], self.detections), (self.events, self.detections + [self.nd])):
            with self.assertRaisesRegex(ValueError, "duplicate"):
                self.build(events=events, detections=dets)

    def test_observed_and_tampered_candidates_rejected(self):
        for key, value in (("evidence_kind", "observed"), ("description", "confirmed attack"), ("reason_id", "corr_fake")):
            with self.subTest(key=key):
                c = dict(self.candidate, **{key: value})
                with self.assertRaises(ValueError):
                    self.build(candidate=c)

    def test_stale_candidate_event_timestamp_or_url_rejected(self):
        for field, value in (("timestamp", "2026-10-24T17:48:55Z"), ("timestamp", "not-utc")):
            with self.subTest(field=field, value=value):
                edited = copy.deepcopy(self.events)
                edited[1][field] = value
                with self.assertRaises(ValueError):
                    self.build(events=edited)
        edited = copy.deepcopy(self.events)
        edited[1]["http"]["url_path"] = "/vulnerabilities/sqli/?id=2%27"
        with self.assertRaises(ValueError):
            self.build(events=edited)

    def test_both_detections_cannot_reference_one_event(self):
        dets = copy.deepcopy(self.detections)
        dets[1]["event_ids"] = ["evt_n"]
        with self.assertRaisesRegex(ValueError, "multiple Detections"):
            self.build(detections=dets)

    def test_wrong_source_and_version_rejected(self):
        events = copy.deepcopy(self.events)
        events[1]["source_type"] = "nginx"
        with self.assertRaisesRegex(ValueError, "one Nginx"):
            self.build(events=events)
        events = copy.deepcopy(self.events)
        events[1]["schema_version"] = "999"
        with self.assertRaisesRegex(ValueError, "schema_version"):
            self.build(events=events)

    def test_empty_candidate_list_returns_empty_and_overlap_rejected(self):
        self.assertEqual(reconstruct_http_candidates([], events=self.events, detections=self.detections), [])
        with self.assertRaisesRegex(ValueError, "overlap"):
            reconstruct_http_candidates([self.candidate, self.candidate], events=self.events, detections=self.detections)

    def test_malformed_candidate_refs_rejected(self):
        for field, values in (("event_ids", ["evt_n", "evt_n"]), ("event_ids", [["evt_n"], "evt_s"]), ("detection_ids", ["x"])):
            with self.subTest(field=field):
                c = dict(self.candidate, **{field: values})
                with self.assertRaises(ValueError):
                    self.build(candidate=c)

    def test_schema_and_backend_incident_validator_when_available(self):
        incident = self.build()
        try:
            from jsonschema import Draft202012Validator
        except ImportError:
            self.skipTest("jsonschema not installed")
        schema_path = ROOT / "docs/specs/schemas/incident.schema.json"
        if not schema_path.is_file():
            self.skipTest("full repository schema not available")
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        Draft202012Validator(schema).validate(incident)
        try:
            from app.repositories.result_repository import PostgresIncidentRepository
        except ImportError:
            self.skipTest("Backend dependencies not installed")
        evt, det, reasons = PostgresIncidentRepository._validate_incident(incident)
        self.assertEqual(evt, incident["event_ids"])
        self.assertEqual(det, incident["detection_ids"])
        self.assertEqual(reasons, incident["correlation_reasons"])

    def test_cli_prints_one_candidate_only(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            paths = {
                "events-nginx": [self.n], "events-suricata": [self.s],
                "detections-nginx": [self.nd], "detections-suricata": [self.sd],
                "candidates": [self.candidate],
            }
            args = []
            for field, records in paths.items():
                path = directory / (field + ".jsonl")
                path.write_text("\n".join(map(json.dumps, records)) + "\n", encoding="utf-8")
                args.extend(["--" + field, str(path)])
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(main(args), 0)
            records = output.getvalue().splitlines()
            self.assertEqual(len(records), 1)
            self.assertEqual(json.loads(records[0]), self.build())


if __name__ == "__main__":
    unittest.main()
