"""Synthetic storage handoff boundary checks; no PostgreSQL connection."""
from __future__ import annotations

import copy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from detection_engine.provenance_storage_handoff import prepare_provenance_storage_handoff
from test_provenance_roundtrip import RoundTripTests


class ProvenanceStorageHandoffTests(unittest.TestCase):
    def setUp(self):
        fixture = RoundTripTests()
        fixture.setUp()
        self.incident = fixture.incident
        self.sidecar = fixture.record

    def build(self, incident=None, sidecar=None):
        return prepare_provenance_storage_handoff(
            self.incident if incident is None else incident,
            self.sidecar if sidecar is None else sidecar,
        )

    def test_valid_row_has_only_approved_columns(self):
        self.assertEqual(self.build(), self.sidecar)

    def test_mutation_of_output_does_not_change_inputs(self):
        before = copy.deepcopy((self.incident, self.sidecar))
        row = self.build()
        row["event_ids"].append("other")
        row["matching_criteria"]["window_seconds"] = 1
        self.assertEqual((self.incident, self.sidecar), before)

    def test_unexpected_raw_field_rejected(self):
        sidecar = dict(self.sidecar, raw_event={"token": "private"})
        with self.assertRaisesRegex(ValueError, "unexpected"):
            self.build(sidecar=sidecar)

    def test_missing_hash_rejected(self):
        sidecar = copy.deepcopy(self.sidecar)
        del sidecar["record_sha256"]
        with self.assertRaisesRegex(ValueError, "unexpected"):
            self.build(sidecar=sidecar)

    def test_changed_reason_description_rejected(self):
        incident = copy.deepcopy(self.incident)
        incident["correlation_reasons"][0]["description"] = "[inferred] changed"
        with self.assertRaises(ValueError):
            self.build(incident=incident)

    def test_missing_incident_detection_rejected(self):
        incident = copy.deepcopy(self.incident)
        incident["detection_ids"] = []
        with self.assertRaises(ValueError):
            self.build(incident=incident)

    def test_tampered_metadata_rejected(self):
        sidecar = copy.deepcopy(self.sidecar)
        sidecar["matching_criteria"]["observed_gap_seconds"] += 1
        with self.assertRaises(ValueError):
            self.build(sidecar=sidecar)

    def test_wrong_incident_rejected(self):
        incident = copy.deepcopy(self.incident)
        incident["incident_id"] = "inc_other"
        with self.assertRaises(ValueError):
            self.build(incident=incident)


if __name__ == "__main__":
    unittest.main()
