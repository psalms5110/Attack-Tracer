"""Synthetic integration tests for PR #33 and PR #34-37 composition.

No test claims that separate RECON-001 and WEB-001 runs are a single attack.
"""
from __future__ import annotations

import copy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "detection-correlation"))

from detection_engine.correlation import correlate_det002
from detection_engine.incident_integration import reconstruct_recon_web_incident
from detection_engine.recon import detect_det001
from detection_engine.recon_web import correlate_recon_web
from detection_engine.rules import detect_det002

BASE = datetime(2026, 11, 14, 10, tzinfo=timezone.utc)


def stamp(offset):
    return (BASE + timedelta(seconds=offset)).isoformat().replace("+00:00", "Z")


def flow(i, port, *, src="192.0.2.10"):
    eid = f"flow_{i}"
    return {
        "schema_version": "0.1.0", "event_id": eid, "timestamp": stamp(i * 2),
        "source_type": "suricata", "event_category": "network", "event_action": "flow",
        "host": None, "user": None, "process": None, "src_ip": src, "src_port": 40000 + i,
        "dst_ip": "192.0.2.20", "dst_port": port, "http": None,
        "source_fields": {"proto": "TCP", "flow_id": i},
        "raw_ref": {"source_id": "synthetic_run_1", "record_locator": eid},
        "raw_event": None,
    }


def web(eid, source, offset, *, src="192.0.2.10"):
    return {
        "schema_version": "0.1.0", "event_id": eid, "timestamp": stamp(offset),
        "source_type": source, "event_category": "web", "event_action": "http_request",
        "host": None, "user": None, "process": None, "src_ip": src, "src_port": None,
        "dst_ip": None if source == "nginx" else "192.0.2.20",
        "dst_port": None if source == "nginx" else 80,
        "http": {"method": "GET", "url_path": "/vulnerabilities/sqli/?id=1%27", "status_code": 200},
        "source_fields": {}, "raw_ref": {"source_id": "synthetic_run_1", "record_locator": eid},
        "raw_event": None,
    }


class IncidentPathIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.flows = [flow(i, p) for i, p in enumerate((22, 80, 443, 8000), start=1)]
        self.s = web("web_s", "suricata", 100)
        self.n = web("web_n", "nginx", 100.2)
        self.events = self.flows + [self.s, self.n]
        self.detections = [
            detect_det001(self.flows, detected_at=BASE)[0],
            detect_det002(self.s, detected_at=BASE),
            detect_det002(self.n, detected_at=BASE),
        ]
        self.manifest = {
            "schema_version": "0.1.0", "run_id": "synthetic_single_run",
            "verification_ref": "private_test_only",
            "event_ids": [e["event_id"] for e in self.events],
            "identity_mapping_checked": True,
            "clock_alignment_checked": True,
        }
        self.recon = correlate_recon_web(self.events, self.detections, verified_run=self.manifest)[0]
        self.http = correlate_det002([self.n], [self.s], [self.detections[2]], [self.detections[1]])[0]

    def build(self, **changes):
        values = {
            "events": self.events,
            "detections": self.detections,
            "verified_run": self.manifest,
            "http_candidate": self.http,
        }
        values.update(changes)
        return reconstruct_recon_web_incident(self.recon, **values)

    def test_recon_only_creates_five_event_one_reason_candidate(self):
        result = self.build(http_candidate=None)
        inc = result["incident"]
        self.assertEqual(len(inc["event_ids"]), 5)
        self.assertEqual(len(inc["detection_ids"]), 2)
        self.assertEqual(len(inc["correlation_reasons"]), 1)
        self.assertEqual(inc["status"], "candidate")
        self.assertIsNone(inc["severity"])
        self.assertIsNone(inc["confidence"])
        self.assertIn("web_s", inc["event_ids"])
        self.assertNotIn("web_n", inc["event_ids"])

    def test_combined_candidate_contains_six_events_three_detections_two_reasons(self):
        result = self.build()
        inc = result["incident"]
        self.assertEqual(len(inc["event_ids"]), 6)
        self.assertEqual(len(inc["detection_ids"]), 3)
        self.assertEqual(len(inc["correlation_reasons"]), 2)
        self.assertEqual(len({r["reason_id"] for r in inc["correlation_reasons"]}), 2)
        self.assertTrue(all(r["description"].startswith("[inferred]") for r in inc["correlation_reasons"]))
        self.assertEqual(inc["start_time"], stamp(2))
        self.assertEqual(inc["end_time"], stamp(100.2))
        self.assertNotIn("attack_path", inc)

    def test_provenance_is_not_in_incident_schema(self):
        result = self.build()
        inc, sidecar = result["incident"], result["unpersisted_provenance_record"]
        self.assertEqual(set(inc), {
            "schema_version", "incident_id", "title", "status", "start_time", "end_time",
            "severity", "confidence", "event_ids", "detection_ids", "correlation_reasons",
        })
        self.assertEqual(sidecar["incident_id"], inc["incident_id"])
        self.assertEqual(sidecar["reason_id"], self.recon["reason_id"])
        self.assertEqual(sidecar["evidence_kind"], "inferred")
        self.assertNotIn("evidence_kind", inc["correlation_reasons"][0])

    def test_missing_attested_det002_event_rejected(self):
        # This extra detection belongs to the attested Run but its referenced
        # Event was omitted from the supplied evidence collection.
        missing_det = copy.deepcopy(self.detections[-1])
        missing_det["detection_id"] = "det_missing_run_event"
        missing_det["event_ids"] = ["missing_nginx_event"]
        manifest = copy.deepcopy(self.manifest)
        manifest["event_ids"].append("missing_nginx_event")
        with self.assertRaisesRegex(ValueError, "attested DET-002 references missing Event"):
            self.build(
                detections=self.detections + [missing_det],
                verified_run=manifest,
            )

    def test_unattested_missing_det002_event_does_not_affect_run(self):
        # An unrelated repository detection must not poison this Run.
        unrelated_det = copy.deepcopy(self.detections[-1])
        unrelated_det["detection_id"] = "det_unrelated_event"
        unrelated_det["event_ids"] = ["unattested_nginx_event"]
        self.assertEqual(
            self.build()["incident"],
            self.build(detections=self.detections + [unrelated_det])["incident"],
        )

    def test_no_attested_nginx_event_is_rejected(self):
        manifest = copy.deepcopy(self.manifest)
        manifest["event_ids"].remove("web_n")
        with self.assertRaisesRegex(ValueError, "fully covered"):
            self.build(verified_run=manifest)

    def test_verified_run_is_required(self):
        with self.assertRaisesRegex(ValueError, "verified_run"):
            self.build(verified_run=None)

    def test_manifest_false_identity_check_rejected(self):
        manifest = dict(self.manifest, identity_mapping_checked=False)
        with self.assertRaises(ValueError):
            self.build(verified_run=manifest)

    def test_http_pair_is_not_treated_as_separate_web_activity(self):
        incident = self.build()["incident"]
        self.assertEqual(sum(eid == "web_s" for eid in incident["event_ids"]), 1)

    def test_nonmatching_http_candidate_rejected(self):
        c = dict(self.http, reason_id="corr_tampered")
        with self.assertRaises(ValueError):
            self.build(http_candidate=c)

    def test_unrelated_suricata_event_cannot_be_attached(self):
        other_s = web("other_s", "suricata", 110)
        other_n = web("other_n", "nginx", 110.1)
        sd, nd = detect_det002(other_s, detected_at=BASE), detect_det002(other_n, detected_at=BASE)
        candidate = correlate_det002([other_n], [other_s], [nd], [sd])[0]
        manifest = dict(self.manifest, event_ids=self.manifest["event_ids"] + ["other_s", "other_n"])
        with self.assertRaisesRegex(ValueError, "not the Recon-Web Suricata Web Event"):
            self.build(events=self.events + [other_s, other_n],
                       detections=self.detections + [sd, nd],
                       verified_run=manifest, http_candidate=candidate)

    def test_http_pair_ambiguous_in_run_rejected(self):
        n2 = web("web_n2", "nginx", 100.1)
        d2 = detect_det002(n2, detected_at=BASE)
        manifest = dict(self.manifest, event_ids=self.manifest["event_ids"] + ["web_n2"])
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            self.build(events=self.events + [n2], detections=self.detections + [d2],
                       verified_run=manifest)

    def test_wrong_http_rule_data_rejected(self):
        dets = copy.deepcopy(self.detections)
        dets[-1]["matched_fields"]["indicator"] = "forged"
        with self.assertRaisesRegex(ValueError, "DET-002 rule"):
            self.build(detections=dets)

    def test_missing_nginx_raw_evidence_reference_rejected(self):
        events = copy.deepcopy(self.events)
        events[-1]["raw_ref"] = None
        with self.assertRaisesRegex(ValueError, "raw evidence reference"):
            self.build(events=events)

    def test_different_recon_client_cannot_link(self):
        events = copy.deepcopy(self.events)
        events[0]["src_ip"] = "192.0.2.99"
        with self.assertRaises(ValueError):
            self.build(events=events)

    def test_runless_recon_only_rejected(self):
        with self.assertRaises(ValueError):
            self.build(verified_run=None, http_candidate=None)

    def test_swapped_input_order_does_not_change_output(self):
        a = self.build()
        b = self.build(events=list(reversed(self.events)),
                       detections=list(reversed(self.detections)))
        self.assertEqual(a, b)

    def test_does_not_mutate_original_inputs(self):
        before = copy.deepcopy([self.events, self.detections, self.recon, self.http, self.manifest])
        self.build()
        self.assertEqual(before, [self.events, self.detections, self.recon, self.http, self.manifest])

    def test_does_not_expose_sensitive_raw_data(self):
        content = json.dumps(self.build(), ensure_ascii=False)
        for secret in ("192.0.2.10", "192.0.2.20", "id=1%27", "private_test_only", "raw_event"):
            with self.subTest(secret=secret):
                self.assertNotIn(secret, content)

    def test_incident_matches_shared_json_schema_when_installed(self):
        try:
            from jsonschema import Draft202012Validator
        except ImportError:
            self.skipTest("jsonschema not installed")
        schema_path = ROOT / "docs/specs/schemas/incident.schema.json"
        if not schema_path.is_file():
            self.skipTest("full checkout schema not available")
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        Draft202012Validator(schema).validate(self.build()["incident"])


if __name__ == "__main__":
    unittest.main()
