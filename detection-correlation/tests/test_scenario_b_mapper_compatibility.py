"""Cross-module contract regression; no database connection or real Lab data."""
import copy
import json
from pathlib import Path
import unittest

from jsonschema import Draft202012Validator
from app.repositories.result_repository import PostgresIncidentRepository
from detection_engine.incident_contract_mapper import build_incident_contract
from detection_engine.scenario_b import reconstruct_scenario_b
from detection_engine.scenario_b_storage import prepare_scenario_b_storage
import test_scenario_b as fixture


class ScenarioBMapperCompatibilityTests(unittest.TestCase):
    def test_canonical_and_storage_contracts_preserve_identity_and_evidence(self):
        sample = fixture.ScenarioBTests()
        sample.setUp()
        schema = json.loads((Path(__file__).resolve().parents[2] /
                             "docs/specs/schemas/incident.schema.json").read_text())
        validator = Draft202012Validator(schema)
        for http in (None, sample.http):
            with self.subTest(optional_http=http is not None):
                inputs = sample.inputs(http_candidate=http)
                preview = reconstruct_scenario_b(**inputs)
                storage = prepare_scenario_b_storage(preview, **inputs)
                before = copy.deepcopy((inputs, preview, storage))
                for incident in (preview["incident"], storage["incident"]):
                    mapped = build_incident_contract(
                        events=list(reversed(inputs["events"])),
                        detections=list(reversed(inputs["detections"])),
                        **{key: value for key, value in incident.items()
                           if key not in {"schema_version", "start_time", "end_time"}}
                    )
                    self.assertEqual(mapped, incident)
                    validator.validate(mapped)
                    # Preparation validates timestamps and fields without accessing DB.
                    PostgresIncidentRepository(None)._prepare_incident(mapped)
                self.assertEqual((inputs, preview, storage), before)

    def test_cross_incident_detection_and_duplicate_reason_cannot_map(self):
        sample = fixture.ScenarioBTests()
        sample.setUp()
        inputs = sample.inputs()
        incident = reconstruct_scenario_b(**inputs)["incident"]
        args = {key: value for key, value in incident.items()
                if key not in {"schema_version", "start_time", "end_time"}}
        detections = copy.deepcopy(inputs["detections"])
        selected = next(d for d in detections if d["detection_id"] in incident["detection_ids"])
        selected["event_ids"].append("web_n")
        with self.assertRaises(ValueError):
            build_incident_contract(events=inputs["events"], detections=detections, **args)
        args["correlation_reasons"] = incident["correlation_reasons"] + [incident["correlation_reasons"][0]]
        with self.assertRaises(ValueError):
            build_incident_contract(events=inputs["events"], detections=inputs["detections"], **args)


if __name__ == "__main__":
    unittest.main()
