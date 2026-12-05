"""Synthetic full-path projection and regression tests."""
import copy
import json
import unittest

from app.repositories.attack_path_repository import PostgresAttackPathRepository
from detection_engine.scenario_b_attack_path import build_scenario_b_attack_path
from detection_engine.scenario_b import reconstruct_scenario_b
from detection_engine.rules import detect_det002
import test_scenario_b as fixture
import test_incident_integration as recon_fixture


class ScenarioBAttackPathTests(unittest.TestCase):
    def setUp(self):
        self.sample = fixture.ScenarioBTests()
        self.sample.setUp()
        self.inputs = self.sample.inputs()
        self.preview = reconstruct_scenario_b(**self.inputs)

    def build(self, preview=None, **changes):
        args = dict(self.inputs, **changes)
        return build_scenario_b_attack_path(self.preview if preview is None else preview, **args)

    def test_contract_and_exact_reason_membership(self):
        path = self.build()
        PostgresAttackPathRepository._validate(path["nodes"], path["edges"])
        inc = self.preview["incident"]
        self.assertEqual(path["incident_id"], inc["incident_id"])
        self.assertEqual(len(path["nodes"]), 8)
        self.assertEqual(len(path["edges"]), 10)
        observed = [e for e in path["edges"] if e["evidence_kind"] == "observed"]
        inferred = [e for e in path["edges"] if e["evidence_kind"] == "inferred"]
        self.assertEqual((len(observed), len(inferred)), (7, 3))
        self.assertTrue(all(e["reason_id"] is None for e in observed))
        self.assertEqual({eid for e in observed for eid in e["event_ids"]}, set(inc["event_ids"]))
        by_reason = {r["reason_id"]: r for r in inc["correlation_reasons"]}
        self.assertEqual({e["reason_id"] for e in inferred}, set(by_reason))
        for edge in inferred:
            self.assertEqual(set(edge["event_ids"]), set(by_reason[edge["reason_id"]]["event_ids"]))

    def test_all_three_inferred_edges_form_exact_chain(self):
        edges = {e["relation"]: e for e in self.build()["edges"] if e["evidence_kind"] == "inferred"}
        rw = edges["candidate_recon_precedes_web"]
        wh = edges["candidate_web_precedes_host"]
        ho = edges["candidate_host_precedes_outbound"]
        self.assertEqual(rw["to_node"], wh["from_node"])
        self.assertEqual(wh["to_node"], ho["from_node"])
        self.assertEqual(set(wh["event_ids"]), {"web_s", self.sample.h["event_id"]})
        self.assertEqual(set(ho["event_ids"]), {self.sample.h["event_id"], self.sample.f["event_id"]})

    def test_host_observation_not_invented_socket_or_ip(self):
        path = self.build()
        types = {n["node_id"]: n["entity_type"] for n in path["nodes"]}
        host_edges = [e for e in path["edges"] if e["relation"] == "recorded_host_execution"]
        self.assertEqual(len(host_edges), 1)
        e = host_edges[0]
        self.assertEqual(e["event_ids"], [self.sample.h["event_id"]])
        self.assertEqual((types[e["from_node"]], types[e["to_node"]]), ("host", "activity"))
        self.assertEqual(e["evidence_kind"], "observed")
        self.assertNotIn("socket", types.values())
        self.assertFalse(any(e["evidence_kind"] == "observed" and
                             types[e["from_node"]] == "host" and types[e["to_node"]] == "ip"
                             for e in path["edges"]))

    def test_optional_nginx_observation(self):
        args = dict(self.inputs, http_candidate=self.sample.http)
        preview = reconstruct_scenario_b(**args)
        path = build_scenario_b_attack_path(preview, **args)
        self.assertEqual((len(path["nodes"]), len(path["edges"])), (9, 11))
        self.assertEqual(sum(e["evidence_kind"] == "inferred" for e in path["edges"]), 3)
        nginx = [e for e in path["edges"] if e["event_ids"] == ["web_n"]]
        self.assertEqual(len(nginx), 1)
        self.assertEqual(nginx[0]["relation"], "recorded_source")

    def test_no_review_or_missing_stage_cannot_render_full_path(self):
        for changes in ({"web_host_links": []}, {"host_outbound_links": []},
                        {"host_outbound_window_seconds": 9}):
            with self.assertRaises(ValueError):
                self.build(**changes)

    def test_tampered_preview_and_reason_rejected(self):
        for change in ("stage", "reason", "incident", "hash"):
            bad = copy.deepcopy(self.preview)
            if change == "stage":
                bad["unpersisted_stage_records"][0]["candidate"]["evidence_kind"] = "observed"
            elif change == "reason":
                bad["incident"]["correlation_reasons"][0]["event_ids"].append("outside")
            elif change == "incident":
                bad["incident"]["status"] = "closed"
            else:
                bad["unpersisted_stage_records"][0]["record_sha256"] = "0" * 64
            with self.assertRaises(ValueError):
                self.build(preview=bad)

    def test_mutated_evidence_or_detections_rejected(self):
        events = copy.deepcopy(self.inputs["events"])
        events[-1]["src_port"] = 45555
        with self.assertRaises(ValueError):
            self.build(events=events)
        detections = copy.deepcopy(self.inputs["detections"])
        detections[-1]["severity"] = "critical"
        with self.assertRaises(ValueError):
            self.build(detections=detections)

    def test_no_private_fields_and_no_mutation(self):
        before = copy.deepcopy((self.preview, self.inputs))
        text = json.dumps(self.build())
        for marker in ("PRIVATE-", "synthetic-private", "192.0.2.", "198.51.100.20",
                       "/usr/bin/dash", "raw_ref", "sha256", "record_locator"):
            self.assertNotIn(marker, text)
        self.assertEqual(before, (self.preview, self.inputs))

    def test_deterministic_order_and_unrelated_inputs(self):
        path = self.build()
        self.assertEqual(path, self.build(events=list(reversed(self.inputs["events"])),
                                         detections=list(reversed(self.inputs["detections"]))))
        extra = recon_fixture.web("outside", "suricata", 101, src="192.0.2.99")
        self.assertEqual(path, self.build(events=self.inputs["events"] + [extra],
                         detections=self.inputs["detections"] + [
                             detect_det002(extra, detected_at=recon_fixture.BASE)]))

    def test_missing_members_or_wrong_run_rejected(self):
        with self.assertRaises(ValueError):
            self.build(events=self.inputs["events"][:-1])
        with self.assertRaises(ValueError):
            self.build(verified_run=dict(self.inputs["verified_run"], run_id="other"))


if __name__ == "__main__":
    unittest.main()
