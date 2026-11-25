
"""Tests for Incident repository validation."""

import unittest

from app.repositories.result_repository import PostgresIncidentRepository


def make_incident() -> dict[str, object]:
    return {
        "schema_version": "0.1.0",
        "incident_id": "inc-test-001",
        "title": "Test incident",
        "status": "candidate",
        "start_time": "2026-10-14T12:00:00Z",
        "end_time": "2026-10-14T12:10:00Z",
        "severity": "medium",
        "confidence": 0.8,
        "event_ids": ["evt-test-001"],
        "detection_ids": ["det-test-001"],
        "correlation_reasons": [
            {
                "reason_id": "reason-test-001",
                "description": "Related events observed",
                "event_ids": ["evt-test-001"],
            }
        ],
    }


class TestIncidentValidation(unittest.TestCase):

    def test_accepts_valid_incident(self):
        event_ids, detection_ids, reasons = (
            PostgresIncidentRepository._validate_incident(
                make_incident()
            )
        )

        self.assertEqual(event_ids, ["evt-test-001"])
        self.assertEqual(detection_ids, ["det-test-001"])
        self.assertEqual(len(reasons), 1)

    def test_accepts_empty_detection_and_reason_lists(self):
        incident = make_incident()
        incident["detection_ids"] = []
        incident["correlation_reasons"] = []

        event_ids, detection_ids, reasons = (
            PostgresIncidentRepository._validate_incident(incident)
        )

        self.assertEqual(event_ids, ["evt-test-001"])
        self.assertEqual(detection_ids, [])
        self.assertEqual(reasons, [])

    def test_rejects_empty_event_ids(self):
        incident = make_incident()
        incident["event_ids"] = []

        with self.assertRaisesRegex(ValueError, "event_ids"):
            PostgresIncidentRepository._validate_incident(incident)

    def test_rejects_duplicate_event_ids(self):
        incident = make_incident()
        incident["event_ids"] = [
            "evt-test-001",
            "evt-test-001",
        ]

        with self.assertRaisesRegex(ValueError, "duplicates"):
            PostgresIncidentRepository._validate_incident(incident)

    def test_rejects_duplicate_detection_ids(self):
        incident = make_incident()
        incident["detection_ids"] = [
            "det-test-001",
            "det-test-001",
        ]

        with self.assertRaisesRegex(ValueError, "duplicates"):
            PostgresIncidentRepository._validate_incident(incident)

    def test_rejects_invalid_status(self):
        incident = make_incident()
        incident["status"] = "active"

        with self.assertRaisesRegex(ValueError, "status"):
            PostgresIncidentRepository._validate_incident(incident)

    def test_rejects_confidence_out_of_range(self):
        incident = make_incident()
        incident["confidence"] = 1.5

        with self.assertRaisesRegex(ValueError, "confidence"):
            PostgresIncidentRepository._validate_incident(incident)

    def test_rejects_reason_without_event_ids(self):
        incident = make_incident()
        incident["correlation_reasons"][0]["event_ids"] = []

        with self.assertRaisesRegex(ValueError, "event_ids"):
            PostgresIncidentRepository._validate_incident(incident)

    def test_rejects_duplicate_reason_ids(self):
        incident = make_incident()
        incident["correlation_reasons"].append(
            {
                "reason_id": "reason-test-001",
                "description": "Duplicate reason",
                "event_ids": ["evt-test-001"],
            }
        )

        with self.assertRaisesRegex(ValueError, "reason_ids"):
            PostgresIncidentRepository._validate_incident(incident)

    def test_rejects_start_time_after_end_time(self):
        incident = make_incident()
        incident["start_time"] = "2026-10-14T12:10:00Z"
        incident["end_time"] = "2026-10-14T12:00:00Z"

        repository = PostgresIncidentRepository(engine=None)

        with self.assertRaisesRegex(
            ValueError,
            "start_time must not be later than end_time",
        ):
            repository.save(incident)

    def test_other_repositories_reject_invalid_input_without_database(self):
        from app.repositories.postgres import PostgresEventRepository
        from app.repositories.attack_path_repository import PostgresAttackPathRepository

        with self.assertRaises(ValueError):
            PostgresEventRepository(engine=None).save({"event_id": ""})
        with self.assertRaises(ValueError):
            PostgresAttackPathRepository(engine=None).save("inc-test", [], [])


if __name__ == "__main__":
    unittest.main()
