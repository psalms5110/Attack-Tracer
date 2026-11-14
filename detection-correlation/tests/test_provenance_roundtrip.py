"""Offline tests for round-trip checks against a Backend-shaped Incident."""
from __future__ import annotations

import copy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from detection_engine.provenance_roundtrip import verify_loaded_incident_provenance
from test_reason_provenance import ReasonProvenanceTests


class RoundTripTests(unittest.TestCase):
    def setUp(self):
        fixtures = ReasonProvenanceTests()
        fixtures.setUp()
        self.record = fixtures.record
        self.reason = fixtures.reason
        self.incident = {
            "schema_version": "0.1.0",
            "incident_id": self.record["incident_id"],
            "event_ids": sorted(self.record["event_ids"] + ["nginx_extra"]),
            "detection_ids": sorted(self.record["detection_ids"] + ["det_nginx"]),
            "correlation_reasons": [{
                "reason_id": self.reason["reason_id"],
                "description": self.reason["description"],
                "event_ids": sorted(self.reason["event_ids"]),
            }],
        }

    def verify(self, incident=None, record=None):
        return verify_loaded_incident_provenance(
            self.incident if incident is None else incident,
            self.record if record is None else record,
        )

    def test_sorted_repository_reason_is_accepted(self):
        self.assertTrue(self.verify())

    def test_swapped_reason_order_is_accepted(self):
        i = copy.deepcopy(self.incident)
        i["correlation_reasons"][0]["event_ids"].reverse()
        self.assertTrue(self.verify(i))

    def test_retrieved_reason_missing_event_fails(self):
        i = copy.deepcopy(self.incident)
        i["correlation_reasons"][0]["event_ids"].pop()
        with self.assertRaisesRegex(ValueError, "references differ"):
            self.verify(i)

    def test_retrieved_reason_extra_event_fails(self):
        i = copy.deepcopy(self.incident)
        i["correlation_reasons"][0]["event_ids"].append("unexpected")
        with self.assertRaisesRegex(ValueError, "references differ"):
            self.verify(i)

    def test_missing_incident_detection_fails(self):
        i = copy.deepcopy(self.incident)
        i["detection_ids"] = []
        with self.assertRaisesRegex(ValueError, "references differ"):
            self.verify(i)

    def test_missing_incident_event_fails(self):
        i = copy.deepcopy(self.incident)
        i["event_ids"] = ["nginx_extra"]
        with self.assertRaisesRegex(ValueError, "references differ"):
            self.verify(i)

    def test_tampered_description_fails(self):
        i = copy.deepcopy(self.incident)
        i["correlation_reasons"][0]["description"] = "[inferred] changed"
        with self.assertRaisesRegex(ValueError, "Backend reason"):
            self.verify(i)

    def test_duplicate_reason_fails(self):
        i = copy.deepcopy(self.incident)
        i["correlation_reasons"].append(copy.deepcopy(i["correlation_reasons"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate Backend Reason"):
            self.verify(i)

    def test_duplicate_reason_event_fails(self):
        i = copy.deepcopy(self.incident)
        i["correlation_reasons"][0]["event_ids"].append(i["correlation_reasons"][0]["event_ids"][0])
        with self.assertRaisesRegex(ValueError, "references"):
            self.verify(i)

    def test_wrong_incident_id_fails(self):
        i = copy.deepcopy(self.incident)
        i["incident_id"] = "inc_wrong"
        with self.assertRaisesRegex(ValueError, "identity"):
            self.verify(i)

    def test_modified_sidecar_digest_fails(self):
        r = copy.deepcopy(self.record)
        r["matching_criteria"]["observed_gap_seconds"] += 1
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            self.verify(record=r)

    def test_inputs_unchanged(self):
        before = copy.deepcopy((self.incident, self.record))
        self.assertTrue(self.verify())
        self.assertEqual((self.incident, self.record), before)


if __name__ == "__main__":
    unittest.main()
