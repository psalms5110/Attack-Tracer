
"""Tests for result repository validation."""

import unittest

from app.repositories.result_repository import PostgresDetectionRepository


def make_detection() -> dict[str, object]:
    return {
        "schema_version": "0.1.0",
        "detection_id": "det-test-001",
        "rule_id": "rule-test-001",
        "rule_version": "1.0.0",
        "detected_at": "2026-10-14T12:50:00Z",
        "detection_type": "test_detection",
        "severity": "medium",
        "confidence": 0.8,
        "reason": "Test detection reason",
        "event_ids": ["evt-test-001"],
        "matched_fields": {"src_ip": "192.0.2.10"},
        "assessment": "suspicious_activity",
    }


class TestDetectionValidation(unittest.TestCase):

    def test_accepts_valid_detection(self):
        detection = make_detection()

        event_ids = PostgresDetectionRepository._validate_detection(
            detection
        )

        self.assertEqual(event_ids, ["evt-test-001"])

    def test_rejects_empty_event_ids(self):
        detection = make_detection()
        detection["event_ids"] = []

        with self.assertRaisesRegex(ValueError, "event_ids"):
            PostgresDetectionRepository._validate_detection(detection)

    def test_rejects_duplicate_event_ids(self):
        detection = make_detection()
        detection["event_ids"] = [
            "evt-test-001",
            "evt-test-001",
        ]

        with self.assertRaisesRegex(ValueError, "duplicates"):
            PostgresDetectionRepository._validate_detection(detection)

    def test_rejects_invalid_confidence(self):
        detection = make_detection()
        detection["confidence"] = 1.5

        with self.assertRaisesRegex(ValueError, "confidence"):
            PostgresDetectionRepository._validate_detection(detection)

    def test_accepts_null_confidence(self):
        detection = make_detection()
        detection["confidence"] = None

        PostgresDetectionRepository._validate_detection(detection)

    def test_rejects_invalid_assessment(self):
        detection = make_detection()
        detection["assessment"] = "successful_attack"

        with self.assertRaisesRegex(ValueError, "assessment"):
            PostgresDetectionRepository._validate_detection(detection)

    def test_rejects_timestamp_without_z(self):
        with self.assertRaisesRegex(ValueError, "ending in Z"):
            PostgresDetectionRepository._parse_utc_timestamp(
                "2026-10-14T12:50:00+09:00",
                "detected_at",
            )

    def test_save_rejects_invalid_input_without_database(self):
        repository = PostgresDetectionRepository(engine=None)
        detection = make_detection()
        detection["detected_at"] = "invalid"
        with self.assertRaises(ValueError):
            repository.save(detection)


if __name__ == "__main__":
    unittest.main()
