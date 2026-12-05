"""Full Scenario B synthetic composition; review assertions are fabricated."""
import copy
import json
from pathlib import Path
import unittest

from detection_engine.scenario_b import reconstruct_scenario_b, verify_scenario_b_preview
from detection_engine.host import ServiceIdentity, detect_det003
from detection_engine.outbound import ReviewedOutboundEndpoint, detect_det004
from detection_engine.rules import detect_det002
from detection_engine.web_host import event_fingerprint
from detection_engine.reason_provenance import verify_reason_provenance_record
from test_incident_integration import IncidentPathIntegrationTests, BASE, stamp, web
from test_host_det003 import event as host_event
from test_outbound_det004 import event as outbound_event


class ScenarioBTests(unittest.TestCase):
    def setUp(self):
        fixture = IncidentPathIntegrationTests()
        fixture.setUp()
        self.identity = ServiceIdentity("synthetic-private-partition", "synthetic-private-host", 1234)
        self.endpoint = ReviewedOutboundEndpoint("synthetic-private-partition",
                                                 "192.0.2.20", "198.51.100.20", "TCP", 443)
        self.h = host_event()
        self.h["timestamp"] = stamp(110)
        self.f = outbound_event()
        self.f.update(timestamp=stamp(120), src_ip="192.0.2.20")
        self.f["source_fields"]["src_ip"] = "192.0.2.20"
        self.f["raw_event"] = None
        self.s = fixture.s
        self.events = fixture.events + [self.h, self.f]
        self.detections = fixture.detections + [
            detect_det003(self.h, identity=self.identity, detected_at=BASE),
            detect_det004(self.f, endpoint=self.endpoint, detected_at=BASE),
        ]
        self.manifest = dict(fixture.manifest, event_ids=[e["event_id"] for e in self.events])
        self.http = fixture.http
        self.wh = self.web_link(self.s, self.h)
        self.ho = self.out_link(self.h, self.f)

    def web_link(self, w, h):
        return {"run_id": self.manifest["run_id"], "web_event_id": w["event_id"],
                "host_event_id": h["event_id"], "review_ref": "PRIVATE-WEB-REVIEW",
                "web_event_sha256": event_fingerprint(w), "host_event_sha256": event_fingerprint(h),
                "request_process_mapping_checked": True}

    def out_link(self, h, f):
        return {"run_id": self.manifest["run_id"], "host_event_id": h["event_id"],
                "outbound_event_id": f["event_id"], "review_ref": "PRIVATE-SOCKET-REVIEW",
                "host_event_sha256": event_fingerprint(h), "outbound_event_sha256": event_fingerprint(f),
                "process_socket_mapping_checked": True, "socket_flow_mapping_checked": True}

    def inputs(self, **changes):
        args = dict(events=self.events, detections=self.detections, identity=self.identity,
                    endpoint=self.endpoint, verified_run=self.manifest,
                    web_host_links=[self.wh], host_outbound_links=[self.ho])
        args.update(changes)
        return args

    def build(self, **changes):
        return reconstruct_scenario_b(**self.inputs(**changes))

    def test_complete_candidate_and_contract(self):
        result = self.build()
        inc = result["incident"]
        self.assertEqual(len(inc["event_ids"]), 7)
        self.assertEqual(len(inc["detection_ids"]), 4)
        self.assertEqual(len(inc["correlation_reasons"]), 3)
        self.assertEqual(inc["status"], "candidate")
        self.assertIsNone(inc["severity"])
        self.assertIsNone(inc["confidence"])
        self.assertEqual(inc["start_time"], stamp(2))
        self.assertEqual(inc["end_time"], stamp(120))
        self.assertNotIn("web_n", inc["event_ids"])
        self.assertEqual(inc["event_ids"][-3:], ["web_s", self.h["event_id"], self.f["event_id"]])
        from jsonschema import Draft202012Validator
        from app.repositories.result_repository import PostgresIncidentRepository
        root = Path(__file__).resolve().parents[2]
        schema = json.loads((root / "docs/specs/schemas/incident.schema.json").read_text())
        Draft202012Validator(schema).validate(inc)
        PostgresIncidentRepository._validate_incident(inc)
        for reason in inc["correlation_reasons"]:
            self.assertEqual(set(reason), {"reason_id", "description", "event_ids"})
            self.assertTrue(set(reason["event_ids"]) <= set(inc["event_ids"]))
            self.assertTrue(reason["description"].startswith("[inferred]"))

    def test_optional_http_pair(self):
        inc = self.build(http_candidate=self.http)["incident"]
        self.assertEqual((len(inc["event_ids"]), len(inc["detection_ids"]),
                          len(inc["correlation_reasons"])), (8, 5, 4))
        self.assertEqual(inc["event_ids"].count("web_s"), 1)
        self.assertIn("web_n", inc["event_ids"])

    def test_missing_link_not_full_candidate(self):
        self.assertIsNone(self.build(web_host_links=[]))
        self.assertIsNone(self.build(host_outbound_links=[]))

    def test_different_web_anchor_not_joined(self):
        w = web("other_web", "suricata", 105, src="192.0.2.99")
        events = self.events + [w]
        dets = self.detections + [detect_det002(w, detected_at=BASE)]
        manifest = dict(self.manifest, event_ids=[e["event_id"] for e in events])
        self.assertIsNone(self.build(events=events, detections=dets, verified_run=manifest,
                                     web_host_links=[self.web_link(w, self.h)]))

    def test_different_host_anchor_not_joined(self):
        h = dict(self.h, event_id="other_host", timestamp=stamp(111))
        events = self.events + [h]
        dets = self.detections + [detect_det003(h, identity=self.identity, detected_at=BASE)]
        manifest = dict(self.manifest, event_ids=[e["event_id"] for e in events])
        self.assertIsNone(self.build(events=events, detections=dets, verified_run=manifest,
                                     host_outbound_links=[self.out_link(h, self.f)]))

    def test_missing_detection_even_optional_nginx_rejected(self):
        with self.assertRaisesRegex(ValueError, "Detection set"):
            self.build(detections=[d for d in self.detections if d["event_ids"] != ["web_n"]])

    def test_cross_run_references_rejected(self):
        bad = copy.deepcopy(self.detections)
        bad[0]["event_ids"].append("outside_run")
        with self.assertRaisesRegex(ValueError, "crosses"):
            self.build(detections=bad)

    def test_tampered_detection_and_snapshot(self):
        bad = copy.deepcopy(self.detections)
        bad[-1]["severity"] = "critical"
        with self.assertRaisesRegex(ValueError, "replay"):
            self.build(detections=bad)
        events = copy.deepcopy(self.events)
        events[-1]["src_port"] = 45555
        with self.assertRaisesRegex(ValueError, "snapshot differs"):
            self.build(events=events)

    def test_time_window_and_ambiguity(self):
        self.assertIsNone(self.build(host_outbound_window_seconds=9))
        h = dict(self.h, event_id="other_host", timestamp=stamp(112))
        events = self.events + [h]
        dets = self.detections + [detect_det003(h, identity=self.identity, detected_at=BASE)]
        manifest = dict(self.manifest, event_ids=[e["event_id"] for e in events])
        self.assertIsNone(self.build(events=events, detections=dets, verified_run=manifest,
                                     web_host_links=[self.wh, self.web_link(self.s, h)]))

    def test_provenance_binding_and_replay(self):
        result = self.build()
        inc = result["incident"]
        recon = result["unpersisted_recon_provenance_record"]
        reason = next(r for r in inc["correlation_reasons"] if r["reason_id"] == recon["reason_id"])
        self.assertTrue(verify_reason_provenance_record(recon, reason, incident_id=inc["incident_id"]))
        self.assertEqual(len(result["unpersisted_stage_records"]), 2)
        for record in result["unpersisted_stage_records"]:
            self.assertEqual(record["incident_id"], inc["incident_id"])
            self.assertEqual(record["candidate"]["evidence_kind"], "inferred")
        self.assertTrue(verify_scenario_b_preview(result, **self.inputs()))
        tampered = copy.deepcopy(result)
        tampered["unpersisted_stage_records"][0]["candidate"]["evidence_kind"] = "observed"
        with self.assertRaisesRegex(ValueError, "regenerated"):
            verify_scenario_b_preview(tampered, **self.inputs())

    def test_determinism_and_safe_projection(self):
        before = copy.deepcopy((self.events, self.detections, self.wh, self.ho))
        result = self.build()
        self.assertEqual(result, self.build(events=list(reversed(self.events)),
                                            detections=list(reversed(self.detections))))
        self.assertEqual(before, (self.events, self.detections, self.wh, self.ho))
        text = json.dumps(result)
        for marker in ("PRIVATE-", "synthetic-private", "192.0.2.20", "198.51.100.20",
                       "/usr/bin/dash", self.wh["web_event_sha256"], self.ho["outbound_event_sha256"]):
            self.assertNotIn(marker, text)

    def test_unrelated_events_do_not_join(self):
        extra = web("unrelated", "suricata", 101, src="192.0.2.99")
        self.assertEqual(self.build(), self.build(events=self.events + [extra],
                         detections=self.detections + [detect_det002(extra, detected_at=BASE)]))


if __name__ == "__main__":
    unittest.main()
