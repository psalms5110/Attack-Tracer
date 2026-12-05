from __future__ import annotations

import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "detection-correlation"))

from detection_engine.incident_contract_mapper import (
    build_incident_contract,
    map_chain_to_incident,
    to_utc_z_timestamp,
)

SCHEMA_PATH = ROOT / "docs/specs/schemas/incident.schema.json"


def _event(eid: str, ts: str) -> dict:
    return {
        "schema_version": "0.1.0",
        "event_id": eid,
        "timestamp": ts,
    }


class IncidentContractMapperTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.events = [
            _event("evt_2", "2026-11-25T10:05:00Z"),
            _event("evt_1", "2026-11-25T10:00:00Z"),
        ]
        cls.reasons = [
            {
                "reason_id": "reason_1",
                "description": "[inferred] Correlated events in sequence",
                "event_ids": ["evt_1", "evt_2"],
            }
        ]
        cls.validator = None
        try:
            from jsonschema import Draft202012Validator

            if SCHEMA_PATH.is_file():
                schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
                cls.validator = Draft202012Validator(schema)
        except ImportError:
            cls.validator = None

    def _assert_schema_if_available(self, incident: dict) -> None:
        if self.validator is not None:
            self.validator.validate(incident)

    def test_build_incident_contract_defaults_and_schema(self) -> None:
        incident = build_incident_contract(
            events=self.events,
            title="Candidate multi-stage sequence",
            detection_ids=["det_1"],
            correlation_reasons=self.reasons,
        )
        self._assert_schema_if_available(incident)
        self.assertEqual(incident["schema_version"], "0.1.0")
        self.assertTrue(incident["incident_id"].startswith("inc_"))
        self.assertEqual(incident["status"], "candidate")
        self.assertIsNone(incident["severity"])
        self.assertIsNone(incident["confidence"])
        self.assertEqual(incident["event_ids"], ["evt_1", "evt_2"])
        self.assertEqual(incident["start_time"], "2026-11-25T10:00:00Z")
        self.assertEqual(incident["end_time"], "2026-11-25T10:05:00Z")

    def test_reversed_event_order_keeps_same_deterministic_incident_id(self) -> None:
        first = build_incident_contract(
            events=self.events,
            title="Deterministic candidate",
            correlation_reasons=self.reasons,
        )
        second = build_incident_contract(
            events=list(reversed(self.events)),
            title="Deterministic candidate",
            correlation_reasons=self.reasons,
        )
        self.assertEqual(first["incident_id"], second["incident_id"])
        self.assertEqual(first, second)

    def test_map_chain_to_incident_produces_candidate(self) -> None:
        chain = {"chain_id": "chain_01", "event_ids": ["evt_1", "evt_2"]}
        incident = map_chain_to_incident(chain, events=self.events)
        self._assert_schema_if_available(incident)
        self.assertEqual(incident["status"], "candidate")
        self.assertIsNone(incident["severity"])
        self.assertIsNone(incident["confidence"])
        self.assertEqual(incident["event_ids"], ["evt_1", "evt_2"])

    def test_fail_closed_on_duplicate_id_and_missing_event(self) -> None:
        with self.assertRaises(ValueError):
            build_incident_contract(
                events=self.events,
                title="Duplicate ID check",
                event_ids=["evt_1", "evt_1"],
            )

        with self.assertRaisesRegex(ValueError, "missing Event"):
            build_incident_contract(
                events=self.events,
                title="Missing Event check",
                event_ids=["evt_1", "evt_missing"],
            )

    def test_to_utc_z_timestamp_normalizes_offset_to_utc(self) -> None:
        self.assertEqual(
            to_utc_z_timestamp("2026-11-25T19:00:00+09:00"),
            "2026-11-25T10:00:00Z",
        )

    def test_reject_empty_events_and_invalid_timestamp(self) -> None:
        with self.assertRaises(ValueError):
            build_incident_contract(events=[], title="Empty")
        for timestamp in ("2026-11-25T10:00Z", "2026-11-31T10:00:00Z",
                          "2026-11-25 10:00:00Z", "invalidZ"):
            with self.subTest(timestamp=timestamp):
                with self.assertRaises(ValueError):
                    build_incident_contract(events=[_event("evt_1", timestamp)], title="Invalid")
                with self.assertRaises(ValueError):
                    to_utc_z_timestamp(timestamp)

    def test_duplicate_reason_identity_and_invalid_container_rejected(self) -> None:
        for reasons in ([self.reasons[0], dict(self.reasons[0], reason_id=" reason_1 ")], {}, ""):
            with self.subTest(reasons=reasons):
                with self.assertRaises(ValueError):
                    build_incident_contract(events=self.events, title="Reasons",
                                            correlation_reasons=reasons)

    def test_supplied_detection_must_belong_to_incident(self) -> None:
        detection = dict(schema_version="0.1.0", detection_id="det_1", event_ids=["evt_1"])
        args = dict(events=self.events, title="Membership", event_ids=["evt_1"],
                    detection_ids=["det_1"])
        self.assertEqual(build_incident_contract(**args, detections=[detection])["detection_ids"],
                         ["det_1"])
        for refs in ([], ["evt_2"], ["unknown"], ["evt_1", "evt_2"], ["evt_1", "evt_1"], "evt_1"):
            with self.subTest(refs=refs):
                with self.assertRaises(ValueError):
                    build_incident_contract(**args, detections=[dict(detection, event_ids=refs)])

    def test_invalid_status_and_severity_are_validation_errors(self) -> None:
        for fields in ({"status": []}, {"severity": {}}):
            with self.assertRaises(ValueError):
                build_incident_contract(events=self.events, title="Invalid", **fields)

    def test_does_not_mutate_input_events(self) -> None:
        snapshot = copy.deepcopy(self.events)
        build_incident_contract(events=self.events, title="Immutability check")
        self.assertEqual(self.events, snapshot)


if __name__ == "__main__":
    unittest.main()