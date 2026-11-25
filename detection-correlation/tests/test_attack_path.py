"""Synthetic Attack Path builder tests, including Backend shape compatibility."""
from __future__ import annotations

import copy
import json
import unittest

from detection_engine.attack_path import build_attack_path
from app.repositories.attack_path_repository import PostgresAttackPathRepository
import test_incident_integration as fixture


class AttackPathTests(unittest.TestCase):
    def setUp(self):
        self.sample = fixture.IncidentPathIntegrationTests("test_combined_candidate_contains_six_events_three_detections_two_reasons")
        self.sample.setUp()
        self.result = self.sample.build()
        self.incident = self.result["incident"]
        self.record = self.result["unpersisted_provenance_record"]

    def build(self, **changes):
        args = dict(incident=self.incident, events=self.sample.events,
                    detections=self.sample.detections, provenance_records=[self.record],
                    verified_run=self.sample.manifest)
        args.update(changes)
        return build_attack_path(**args)

    def test_generated_path_matches_backend_contract_and_reason_membership(self):
        path = self.build()
        PostgresAttackPathRepository._validate(path["nodes"], path["edges"])
        self.assertEqual(path["incident_id"], self.incident["incident_id"])
        inferred = [edge for edge in path["edges"] if edge["evidence_kind"] == "inferred"]
        self.assertEqual(len(inferred), 1)
        self.assertEqual(inferred[0]["reason_id"], self.record["reason_id"])
        self.assertEqual(set(inferred[0]["event_ids"]), set(self.record["event_ids"]))
        self.assertEqual(inferred[0]["relation"], "candidate_recon_precedes_web")
        observed = [e for e in path["edges"] if e["evidence_kind"] == "observed"]
        self.assertEqual(len(observed), 5)
        self.assertTrue(all(e["reason_id"] is None for e in observed))
        self.assertEqual({eid for edge in observed for eid in edge["event_ids"]}, set(self.incident["event_ids"]))

    def test_missing_provenance_never_guesses_inference(self):
        path = self.build(provenance_records=[], verified_run=None)
        self.assertEqual(len(path["edges"]), 11)
        self.assertTrue(all(e["evidence_kind"] == "observed" for e in path["edges"]))

    def test_nginx_missing_destination_remains_missing(self):
        path = self.build()
        nginx = [e for e in path["edges"] if e["event_ids"] == ["web_n"]]
        self.assertEqual(len(nginx), 1)
        self.assertEqual(nginx[0]["relation"], "recorded_source")

    def test_deterministic_under_input_permutation_and_no_input_mutation(self):
        original = copy.deepcopy((self.incident, self.sample.events, self.sample.detections, self.record))
        reversed_inc = copy.deepcopy(self.incident)
        for k in ("event_ids", "detection_ids", "correlation_reasons"):
            reversed_inc[k].reverse()
        self.assertEqual(self.build(), self.build(
            incident=reversed_inc, events=list(reversed(self.sample.events)),
            detections=list(reversed(self.sample.detections))))
        self.assertEqual(original, (self.incident, self.sample.events, self.sample.detections, self.record))

    def test_no_raw_payload_or_ip_in_graph(self):
        events = copy.deepcopy(self.sample.events)
        events[-1]["raw_event"] = "PRIVATE-SECRET"
        text = json.dumps(self.build(events=events))
        for secret in ("192.0.2.", "PRIVATE-SECRET", "record_locator", "url_path", "synthetic_run_1"):
            self.assertNotIn(secret, text)

    def test_missing_or_duplicate_members_rejected(self):
        with self.assertRaises(ValueError):
            self.build(events=self.sample.events[:-1])
        with self.assertRaises(ValueError):
            self.build(events=self.sample.events + [self.sample.events[0]])
        bad = copy.deepcopy(self.incident)
        bad["correlation_reasons"][0]["event_ids"].append("outside")
        with self.assertRaises(ValueError):
            self.build(incident=bad)

    def test_missing_manifest_and_tampered_sidecar_rejected(self):
        with self.assertRaises(ValueError):
            self.build(verified_run=None)
        bad = copy.deepcopy(self.record)
        bad["record_sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            self.build(provenance_records=[bad])
        bad_manifest = copy.deepcopy(self.sample.manifest)
        bad_manifest["event_ids"].append("absent")
        with self.assertRaises(ValueError):
            self.build(verified_run=bad_manifest)

    def test_changed_evidence_or_different_run_cannot_reuse_reason(self):
        events = copy.deepcopy(self.sample.events)
        events[-2]["src_ip"] = "192.0.2.99"
        with self.assertRaises(ValueError):
            self.build(events=events)
        manifest = copy.deepcopy(self.sample.manifest)
        manifest["run_id"] = "another_run"
        with self.assertRaises(ValueError):
            self.build(verified_run=manifest)

    def test_unsupported_host_only_returns_no_path(self):
        event = copy.deepcopy(self.sample.events[0])
        event.update(source_type="auditd", event_category="host", event_action="process_exec",
                     src_ip=None, dst_ip=None)
        inc = dict(self.incident, event_ids=[event["event_id"]], detection_ids=[], correlation_reasons=[])
        self.assertIsNone(self.build(incident=inc, events=[event], detections=[],
                                     provenance_records=[], verified_run=None))

    def test_unrelated_events_not_projected(self):
        extra = fixture.flow(99, 8080, src="192.0.2.99")
        self.assertEqual(self.build(), self.build(events=self.sample.events + [extra]))


if __name__ == "__main__":
    unittest.main()
