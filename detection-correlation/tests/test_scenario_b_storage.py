"""Synthetic storage projection tests; no PostgreSQL write is performed."""
import copy
import json
from pathlib import Path
import unittest

from app.repositories.attack_path_repository import PostgresAttackPathRepository
from app.repositories.result_repository import PostgresIncidentRepository
from detection_engine.scenario_b import reconstruct_scenario_b
from detection_engine.scenario_b_storage import (
    prepare_scenario_b_storage, verify_scenario_b_storage,
    verify_loaded_scenario_b_storage,
)
import test_scenario_b as fixture
import test_incident_integration as partial_fixture


class ScenarioBStorageTests(unittest.TestCase):
    def setUp(self):
        self.sample = fixture.ScenarioBTests()
        self.sample.setUp()
        self.inputs = self.sample.inputs(http_candidate=self.sample.http)
        self.preview = reconstruct_scenario_b(**self.inputs)

    def build(self, **changes):
        return prepare_scenario_b_storage(self.preview, **dict(self.inputs, **changes))

    def verify(self, bundle, incident=None, path=None):
        return verify_loaded_scenario_b_storage(
            bundle["incident"] if incident is None else incident,
            bundle["attack_path"] if path is None else path,
            bundle=bundle, preview=self.preview, **self.inputs,
        )

    def test_partial_and_full_reason_ids_disjoint(self):
        partial = partial_fixture.IncidentPathIntegrationTests()
        partial.setUp()
        old = partial.build()["incident"]
        old_ids = {r["reason_id"] for r in old["correlation_reasons"]}
        canonical_ids = {r["reason_id"] for r in self.preview["incident"]["correlation_reasons"]}
        self.assertEqual(len(old_ids & canonical_ids), 2)
        result = self.build()
        new_ids = {r["reason_id"] for r in result["incident"]["correlation_reasons"]}
        self.assertTrue(old_ids.isdisjoint(new_ids))
        self.assertTrue(canonical_ids.isdisjoint(new_ids))
        self.assertEqual(len(new_ids), 4)
        self.assertEqual(result["incident"]["incident_id"], self.preview["incident"]["incident_id"])

    def test_existing_contract_and_exact_graph_reason_membership(self):
        bundle = self.build()
        inc, path = bundle["incident"], bundle["attack_path"]
        PostgresIncidentRepository._validate_incident(inc)
        PostgresAttackPathRepository._validate(path["nodes"], path["edges"])
        from jsonschema import Draft202012Validator
        root = Path(__file__).resolve().parents[2]
        schema = json.loads((root / "docs/specs/schemas/incident.schema.json").read_text())
        Draft202012Validator(schema).validate(inc)
        reasons = {r["reason_id"]: r for r in inc["correlation_reasons"]}
        self.assertEqual((len(inc["event_ids"]), len(inc["detection_ids"]), len(reasons)), (8, 5, 4))
        self.assertEqual(path["incident_id"], inc["incident_id"])
        inferred = [e for e in path["edges"] if e["evidence_kind"] == "inferred"]
        self.assertEqual(len(inferred), 3)
        for edge in inferred:
            self.assertEqual(set(edge["event_ids"]), set(reasons[edge["reason_id"]]["event_ids"]))
        self.assertTrue(all(e["reason_id"] is None for e in path["edges"] if e["evidence_kind"] == "observed"))

    def test_binding_preserves_canonical_records_and_reason_content(self):
        result = self.build()
        binding = result["unpersisted_reason_binding"]
        self.assertEqual(binding["canonical_recon_provenance"], self.preview["unpersisted_recon_provenance_record"])
        self.assertEqual(binding["canonical_stage_records"], self.preview["unpersisted_stage_records"])
        original = {r["reason_id"]: r for r in self.preview["incident"]["correlation_reasons"]}
        projected = {r["reason_id"]: r for r in result["incident"]["correlation_reasons"]}
        self.assertEqual(len(binding["reason_bindings"]), len(original))
        for row in binding["reason_bindings"]:
            old = original[row["canonical_reason_id"]]
            new = projected[row["storage_reason_id"]]
            self.assertEqual(dict(new, reason_id=old["reason_id"]), old)
        self.assertTrue(verify_scenario_b_storage(result, preview=self.preview, **self.inputs))

    def test_deterministic_no_mutation(self):
        original = copy.deepcopy((self.preview, self.inputs))
        self.assertEqual(self.build(), self.build(events=list(reversed(self.inputs["events"])),
                                                  detections=list(reversed(self.inputs["detections"]))))
        self.assertEqual(original, (self.preview, self.inputs))

    def test_readback_accepts_repository_order_and_time_format(self):
        bundle = self.build()
        inc = copy.deepcopy(bundle["incident"])
        inc["event_ids"].reverse()
        inc["detection_ids"].reverse()
        inc["correlation_reasons"].reverse()
        for reason in inc["correlation_reasons"]:
            reason["event_ids"].reverse()
        inc["start_time"] = inc["start_time"].replace("Z", ".000000Z")
        self.assertTrue(self.verify(bundle, incident=inc))

    def test_readback_rejects_changed_reason_graph_or_status(self):
        bundle = self.build()
        for change in ("reason", "edge", "status", "duplicate"):
            inc, path = copy.deepcopy((bundle["incident"], bundle["attack_path"]))
            if change == "reason":
                inc["correlation_reasons"][0]["description"] = "changed"
            elif change == "edge":
                next(e for e in path["edges"] if e["reason_id"])["reason_id"] = "outside"
            elif change == "status":
                inc["status"] = "closed"
            else:
                inc["event_ids"].append(inc["event_ids"][0])
            with self.assertRaises(ValueError):
                self.verify(bundle, incident=inc, path=path)

    def test_binding_tamper_rejected_even_with_recomputed_digest(self):
        from detection_engine.web_host import event_fingerprint
        bundle = self.build()
        binding = bundle["unpersisted_reason_binding"]
        binding["reason_bindings"][0]["canonical_reason_id"] = "changed"
        binding.pop("binding_sha256")
        binding["binding_sha256"] = event_fingerprint(binding)
        with self.assertRaisesRegex(ValueError, "regenerated"):
            verify_scenario_b_storage(bundle, preview=self.preview, **self.inputs)

    def test_changed_preview_or_missing_review_cannot_prepare(self):
        bad = copy.deepcopy(self.preview)
        bad["unpersisted_stage_records"][0]["record_sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            prepare_scenario_b_storage(bad, **self.inputs)
        with self.assertRaises(ValueError):
            self.build(web_host_links=[])

    def test_no_sensitive_values_in_projection(self):
        text = json.dumps(self.build())
        for marker in ("PRIVATE-", "synthetic-private", "192.0.2.", "198.51.100.20",
                       "/usr/bin/dash", "raw_ref", "record_locator"):
            self.assertNotIn(marker, text)

    def test_no_optional_http_pair(self):
        args = dict(self.inputs, http_candidate=None)
        preview = reconstruct_scenario_b(**args)
        bundle = prepare_scenario_b_storage(preview, **args)
        self.assertEqual(len(bundle["incident"]["correlation_reasons"]), 3)
        self.assertEqual(len(bundle["unpersisted_reason_binding"]["reason_bindings"]), 3)
        self.assertTrue(verify_scenario_b_storage(bundle, preview=preview, **args))


if __name__ == "__main__":
    unittest.main()
