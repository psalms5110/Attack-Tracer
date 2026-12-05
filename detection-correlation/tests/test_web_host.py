"""Synthetic Web-Host review contract; no real request/process proof."""
import copy
from datetime import datetime, timezone
import json
import unittest

from detection_engine.host import ServiceIdentity, detect_det003
from detection_engine.rules import detect_det002
from detection_engine.web_host import correlate_web_host, event_fingerprint
from test_host_det003 import event as host_event
from test_incident_integration import web as web_event

NOW = datetime(2026, 11, 24, tzinfo=timezone.utc)


class WebHostTests(unittest.TestCase):
    def setUp(self):
        self.identity = ServiceIdentity("synthetic-private-partition",
                                        "synthetic-private-host", 1234)
        self.w = web_event("web_s", "suricata", 100)
        self.w["timestamp"] = "2026-11-24T00:00:00Z"
        self.h = host_event()
        self.h["timestamp"] = "2026-11-24T00:00:10Z"
        self.events = [self.w, self.h]
        self.detections = [detect_det002(self.w, detected_at=NOW),
                           detect_det003(self.h, identity=self.identity, detected_at=NOW)]
        self.manifest = {
            "schema_version": "0.1.0", "run_id": "private_run",
            "verification_ref": "private_manifest",
            "event_ids": [e["event_id"] for e in self.events],
            "identity_mapping_checked": True, "clock_alignment_checked": True,
        }
        self.link = self.review(self.w, self.h)

    def review(self, web, host):
        return {"run_id": self.manifest["run_id"],
                "web_event_id": web["event_id"], "host_event_id": host["event_id"],
                "review_ref": "private_request_process_review",
                "web_event_sha256": event_fingerprint(web),
                "host_event_sha256": event_fingerprint(host),
                "request_process_mapping_checked": True}

    def run_rule(self, **changes):
        args = dict(events=self.events, detections=self.detections,
                    identity=self.identity, verified_run=self.manifest,
                    reviewed_links=[self.link])
        args.update(changes)
        return correlate_web_host(**args)

    def test_positive_and_safe_projection(self):
        result = self.run_rule()
        self.assertEqual(len(result), 1)
        item = result[0]
        self.assertEqual(item["relation_type"], "candidate_web_precedes_host")
        self.assertEqual(item["evidence_kind"], "inferred")
        self.assertEqual(item["event_ids"], [e["event_id"] for e in self.events])
        self.assertEqual(item["matching_criteria"]["observed_gap_seconds"], 10)
        self.assertEqual(item["detection_ids"], [d["detection_id"] for d in self.detections])
        text = json.dumps(item)
        for secret in ("private_run", "private_manifest", "private_request_process_review",
                       "synthetic-private", "192.0.2.", "/usr/bin/dash", "PRIVATE-",
                       self.link["web_event_sha256"], self.link["host_event_sha256"]):
            self.assertNotIn(secret, text)

    def test_no_review_or_run_no_link(self):
        self.assertEqual(self.run_rule(reviewed_links=[]), [])
        self.assertEqual(self.run_rule(verified_run=None), [])

    def test_wrong_run_or_unchecked_review_rejected(self):
        for changes in ({"run_id": "other"}, {"request_process_mapping_checked": False},
                        {"review_ref": ""}, {"host_event_id": "outside"}):
            with self.assertRaises(ValueError):
                self.run_rule(reviewed_links=[dict(self.link, **changes)])

    def test_snapshot_mutation_rejected(self):
        events = copy.deepcopy(self.events)
        events[1]["raw_ref"]["record_locator"] = "changed"
        with self.assertRaisesRegex(ValueError, "snapshot differs"):
            self.run_rule(events=events)

    def test_incomplete_run_or_duplicate_ids(self):
        with self.assertRaises(ValueError):
            self.run_rule(events=[self.w])
        with self.assertRaises(ValueError):
            self.run_rule(events=self.events + [self.w])
        with self.assertRaises(ValueError):
            self.run_rule(reviewed_links=[self.link, self.link])

    def test_tampered_or_missing_detection_rejected(self):
        bad = copy.deepcopy(self.detections)
        bad[1]["matched_fields"]["successful_exec"] = False
        with self.assertRaisesRegex(ValueError, "regenerated"):
            self.run_rule(detections=bad)
        with self.assertRaisesRegex(ValueError, "lacks"):
            self.run_rule(detections=self.detections[:1])

    def test_wrong_service_identity_rejected(self):
        with self.assertRaisesRegex(ValueError, "regenerated"):
            self.run_rule(identity=ServiceIdentity(self.identity.source_id,
                                                  self.identity.host, 4321))

    def test_strict_order_and_window(self):
        for time in ("2026-11-23T23:59:59Z", self.w["timestamp"],
                     "2026-11-24T00:01:01Z"):
            h = dict(self.h, timestamp=time)
            self.assertEqual(self.run_rule(events=[self.w, h],
                                           reviewed_links=[self.review(self.w, h)]), [])
        self.assertEqual(self.run_rule(window_seconds=9), [])
        self.assertEqual(len(self.run_rule(window_seconds=10)), 1)

    def test_ambiguous_review_links_not_selected(self):
        h2 = dict(self.h, event_id="host_second", timestamp="2026-11-24T00:00:11Z")
        manifest = dict(self.manifest, event_ids=self.manifest["event_ids"] + ["host_second"])
        self.assertEqual(self.run_rule(
            events=self.events + [h2],
            detections=self.detections + [detect_det003(h2, identity=self.identity, detected_at=NOW)],
            verified_run=manifest, reviewed_links=[self.link, self.review(self.w, h2)],
        ), [])

    def test_determinism_and_no_mutation(self):
        original = copy.deepcopy((self.events, self.detections, self.manifest, self.link))
        self.assertEqual(self.run_rule(), self.run_rule(events=list(reversed(self.events)),
                                                       detections=list(reversed(self.detections))))
        self.assertEqual(original, (self.events, self.detections, self.manifest, self.link))

    def test_bad_manifest_and_window(self):
        with self.assertRaises(ValueError):
            self.run_rule(verified_run=dict(self.manifest, clock_alignment_checked=False))
        for window in (False, 0, float("nan"), 3601):
            with self.assertRaises(ValueError):
                self.run_rule(window_seconds=window)

    def test_nginx_is_not_used_as_suricata_anchor(self):
        w = dict(self.w, source_type="nginx")
        with self.assertRaisesRegex(ValueError, "Suricata"):
            self.run_rule(events=[w, self.h],
                          detections=[detect_det002(w, detected_at=NOW), self.detections[1]],
                          reviewed_links=[self.review(w, self.h)])


if __name__ == "__main__":
    unittest.main()
