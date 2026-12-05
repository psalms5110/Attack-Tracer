"""Synthetic Host-Outbound review contract, not real Lab evidence."""
import copy
from datetime import datetime, timezone
import json
import unittest

from detection_engine.host import ServiceIdentity, detect_det003
from detection_engine.outbound import ReviewedOutboundEndpoint, detect_det004
from detection_engine.host_outbound import correlate_host_outbound
from detection_engine.web_host import event_fingerprint
from test_host_det003 import event as host_event
from test_outbound_det004 import event as outbound_event

NOW = datetime(2026, 11, 24, tzinfo=timezone.utc)


class HostOutboundTests(unittest.TestCase):
    def setUp(self):
        self.identity = ServiceIdentity("synthetic-private-partition", "synthetic-private-host", 1234)
        self.endpoint = ReviewedOutboundEndpoint("synthetic-private-partition",
                                                "192.0.2.10", "198.51.100.20", "TCP", 443)
        self.h, self.f = host_event(), outbound_event()
        self.f["timestamp"] = "2026-11-24T00:00:10Z"
        self.events = [self.h, self.f]
        self.detections = [detect_det003(self.h, identity=self.identity, detected_at=NOW),
                           detect_det004(self.f, endpoint=self.endpoint, detected_at=NOW)]
        self.manifest = {
            "schema_version": "0.1.0", "run_id": "private_run",
            "verification_ref": "private_manifest",
            "event_ids": [e["event_id"] for e in self.events],
            "identity_mapping_checked": True, "clock_alignment_checked": True,
        }
        self.link = self.review(self.h, self.f)

    def review(self, host, flow):
        return {"run_id": self.manifest["run_id"],
                "host_event_id": host["event_id"], "outbound_event_id": flow["event_id"],
                "review_ref": "private_socket_review",
                "host_event_sha256": event_fingerprint(host),
                "outbound_event_sha256": event_fingerprint(flow),
                "process_socket_mapping_checked": True, "socket_flow_mapping_checked": True}

    def run_rule(self, **changes):
        args = dict(events=self.events, detections=self.detections,
                    identity=self.identity, endpoint=self.endpoint,
                    verified_run=self.manifest, reviewed_links=[self.link])
        args.update(changes)
        return correlate_host_outbound(**args)

    def test_positive_and_safe_output(self):
        item, = self.run_rule()
        self.assertEqual(item["relation_type"], "candidate_host_precedes_outbound")
        self.assertEqual(item["evidence_kind"], "inferred")
        self.assertEqual(item["event_ids"], [e["event_id"] for e in self.events])
        self.assertEqual(item["detection_ids"], [d["detection_id"] for d in self.detections])
        self.assertEqual(item["matching_criteria"]["observed_gap_seconds"], 10)
        text = json.dumps(item)
        for marker in ("private_run", "private_manifest", "private_socket_review",
                       "synthetic-private", "192.0.2.10", "198.51.100.20", "PRIVATE-",
                       self.link["host_event_sha256"], self.link["outbound_event_sha256"]):
            self.assertNotIn(marker, text)

    def test_no_review_or_run(self):
        self.assertEqual(self.run_rule(reviewed_links=[]), [])
        self.assertEqual(self.run_rule(verified_run=None), [])

    def test_incomplete_or_invalid_review(self):
        for changes in ({"run_id": "other"}, {"process_socket_mapping_checked": False},
                        {"socket_flow_mapping_checked": False}, {"review_ref": ""},
                        {"outbound_event_id": "outside"}):
            with self.assertRaises(ValueError):
                self.run_rule(reviewed_links=[dict(self.link, **changes)])

    def test_snapshot_change_rejected(self):
        events = copy.deepcopy(self.events)
        events[1]["src_port"] = 44444
        with self.assertRaisesRegex(ValueError, "snapshot differs"):
            self.run_rule(events=events)

    def test_missing_or_duplicate_inputs(self):
        for changes in ({"events": [self.h]}, {"events": self.events + [self.h]},
                        {"reviewed_links": [self.link, self.link]},
                        {"detections": self.detections + [self.detections[0]]}):
            with self.assertRaises(ValueError):
                self.run_rule(**changes)

    def test_tampered_or_missing_detection(self):
        bad = copy.deepcopy(self.detections)
        bad[1]["matched_fields"]["reviewed_endpoint_matched"] = False
        with self.assertRaisesRegex(ValueError, "regenerated"):
            self.run_rule(detections=bad)
        with self.assertRaisesRegex(ValueError, "lacks"):
            self.run_rule(detections=self.detections[:1])

    def test_wrong_policy(self):
        with self.assertRaisesRegex(ValueError, "regenerated"):
            self.run_rule(endpoint=ReviewedOutboundEndpoint(self.endpoint.source_id,
                          self.endpoint.internal_ip, self.endpoint.external_ip, "TCP", 80))
        with self.assertRaisesRegex(ValueError, "regenerated"):
            self.run_rule(identity=ServiceIdentity(self.identity.source_id,
                                                  self.identity.host, 4321))

    def test_observed_order_and_window(self):
        for stamp in ("2026-11-23T23:59:59Z", self.h["timestamp"], "2026-11-24T00:01:01Z"):
            flow = dict(self.f, timestamp=stamp)
            self.assertEqual(self.run_rule(events=[self.h, flow],
                             reviewed_links=[self.review(self.h, flow)]), [])
        self.assertEqual(self.run_rule(window_seconds=9), [])
        self.assertEqual(len(self.run_rule(window_seconds=10)), 1)

    def delayed_flow(self, start="2026-11-24T00:00:10.293091+0000",
                     end="2026-11-24T00:00:10.313763+0000"):
        flow = copy.deepcopy(self.f)
        flow["timestamp"] = "2026-11-24T00:01:16.113798Z"
        flow["raw_event"]["timestamp"] = "2026-11-24T00:01:16.113798+0000"
        flow["raw_event"]["flow"].update(start=start, end=end)
        return flow

    def test_delayed_flow_uses_start_without_changing_event(self):
        flow = self.delayed_flow()
        before = copy.deepcopy(flow)
        item, = self.run_rule(events=[self.h, flow], reviewed_links=[self.review(self.h, flow)])
        self.assertEqual(item["reason_version"], "0.2.0")
        self.assertEqual(item["matching_criteria"]["time_basis"], "suricata_flow_start")
        self.assertAlmostEqual(item["matching_criteria"]["observed_gap_seconds"], 10.293091)
        self.assertAlmostEqual(item["matching_criteria"]["flow_report_delay_seconds"], 65.800035)
        self.assertEqual(flow, before)
        self.assertNotEqual(item["reason_id"], self.run_rule()[0]["reason_id"])
        self.assertEqual(self.run_rule()[0]["reason_version"], "0.1.0")

    def test_delayed_flow_cannot_hide_wrong_start_order(self):
        flow = self.delayed_flow(start="2026-11-23T23:59:59Z")
        self.assertEqual(self.run_rule(events=[self.h, flow],
                         reviewed_links=[self.review(self.h, flow)]), [])
        flow = self.delayed_flow(start="2026-11-24T00:01:01Z",
                                 end="2026-11-24T00:01:02Z")
        self.assertEqual(self.run_rule(events=[self.h, flow],
                         reviewed_links=[self.review(self.h, flow)]), [])

    def test_invalid_flow_interval_does_not_fall_back(self):
        for start, end in ((None, "2026-11-24T00:00:10Z"),
                           ("2026-11-24T00:00:10", "2026-11-24T00:00:11Z"),
                           ("2026-11-24T00:00:12Z", "2026-11-24T00:00:11Z"),
                           ("2026-11-24T00:00:10Z", "2026-11-24T00:02:00Z")):
            flow = self.delayed_flow(start, end)
            with self.assertRaises(ValueError):
                self.run_rule(events=[self.h, flow], reviewed_links=[self.review(self.h, flow)])
        flow = self.delayed_flow()
        del flow["raw_event"]["flow"]["end"]
        with self.assertRaises(ValueError):
            self.run_rule(events=[self.h, flow], reviewed_links=[self.review(self.h, flow)])
        flow = self.delayed_flow()
        flow["raw_event"]["timestamp"] = "2026-11-24T00:01:17Z"
        with self.assertRaises(ValueError):
            self.run_rule(events=[self.h, flow], reviewed_links=[self.review(self.h, flow)])

    def test_ambiguous_review_even_outside_window(self):
        flow = copy.deepcopy(self.f)
        flow.update(event_id="other_flow", timestamp="2026-11-24T00:02:00Z")
        flow["source_fields"]["flow_id"] = 2
        manifest = dict(self.manifest, event_ids=self.manifest["event_ids"] + ["other_flow"])
        self.assertEqual(self.run_rule(
            events=self.events + [flow],
            detections=self.detections + [detect_det004(flow, endpoint=self.endpoint, detected_at=NOW)],
            verified_run=manifest, reviewed_links=[self.link, self.review(self.h, flow)]), [])

    def test_duplicate_flow_event_without_detection_still_blocks(self):
        flow = copy.deepcopy(self.f)
        flow["event_id"] = "duplicate_flow"
        flow["source_fields"]["flow_id"] = "000" + str(self.f["source_fields"]["flow_id"])
        manifest = dict(self.manifest, event_ids=self.manifest["event_ids"] + ["duplicate_flow"])
        self.assertEqual(self.run_rule(events=self.events + [flow], verified_run=manifest), [])

    def test_invalid_window_or_manifest(self):
        for window in (False, 0, float("nan"), 3601):
            with self.assertRaises(ValueError):
                self.run_rule(window_seconds=window)
        with self.assertRaises(ValueError):
            self.run_rule(verified_run=dict(self.manifest, clock_alignment_checked=False))

    def test_deterministic_no_mutation(self):
        before = copy.deepcopy((self.events, self.detections, self.manifest, self.link))
        self.assertEqual(self.run_rule(), self.run_rule(events=list(reversed(self.events)),
                                                       detections=list(reversed(self.detections))))
        self.assertEqual(before, (self.events, self.detections, self.manifest, self.link))


if __name__ == "__main__":
    unittest.main()
