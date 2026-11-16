
"""PostgreSQL integration tests for Detection, Incident, and Attack Path."""

import os
import unittest

from sqlalchemy import delete
from app.database import create_database_engine
from app.repositories.postgres import (
    events_table,
    detections_table,
    detection_events_table,
    incidents_table,
    incident_events_table,
    incident_detections_table,
    correlation_reasons_table,
    correlation_reason_events_table,
    incident_attack_paths_table,
)
from app.repositories.postgres import PostgresEventRepository
from app.repositories.result_repository import (
    PostgresDetectionRepository,
    PostgresIncidentRepository,
)
from app.repositories.attack_path_repository import (
    PostgresAttackPathRepository,
)


@unittest.skipUnless(
    os.getenv("RUN_POSTGRES_TESTS") == "1",
    "Set RUN_POSTGRES_TESTS=1 to run PostgreSQL integration tests.",
)
class TestResultRepositoryIntegration(unittest.TestCase):

    EVENT_ID = "integration-event-001"
    DETECTION_ID = "integration-detection-001"
    INCIDENT_ID = "integration-incident-001"
    REASON_ID = "integration-reason-001"

    @classmethod
    def setUpClass(cls):
        cls.engine = create_database_engine()

        cls.event_repository = PostgresEventRepository(cls.engine)
        cls.detection_repository = PostgresDetectionRepository(cls.engine)
        cls.incident_repository = PostgresIncidentRepository(cls.engine)
        cls.attack_path_repository = PostgresAttackPathRepository(cls.engine)

        cls.event_repository.create_tables()

    @classmethod
    def tearDownClass(cls):
        cls.engine.dispose()

    def clean_records(self):
        """Remove only records owned by this test class."""
        with self.engine.begin() as connection:
            connection.execute(
                delete(correlation_reason_events_table).where(
                    correlation_reason_events_table.c.reason_id
                    == self.REASON_ID
                )
            )
            connection.execute(
                delete(incident_attack_paths_table).where(
                    incident_attack_paths_table.c.incident_id
                    == self.INCIDENT_ID
                )
            )
            connection.execute(
                delete(incident_detections_table).where(
                    incident_detections_table.c.incident_id
                    == self.INCIDENT_ID
                )
            )
            connection.execute(
                delete(incident_events_table).where(
                    incident_events_table.c.incident_id
                    == self.INCIDENT_ID
                )
            )
            connection.execute(
                delete(correlation_reasons_table).where(
                    correlation_reasons_table.c.reason_id
                    == self.REASON_ID
                )
            )
            connection.execute(
                delete(detection_events_table).where(
                    detection_events_table.c.detection_id
                    == self.DETECTION_ID
                )
            )
            connection.execute(
                delete(incidents_table).where(
                    incidents_table.c.incident_id
                    == self.INCIDENT_ID
                )
            )
            connection.execute(
                delete(detections_table).where(
                    detections_table.c.detection_id
                    == self.DETECTION_ID
                )
            )
            connection.execute(
                delete(events_table).where(
                    events_table.c.event_id == self.EVENT_ID
                )
            )

    def setUp(self):
        self.clean_records()

    def tearDown(self):
        self.clean_records()

    def create_event(self):
        self.event_repository.save({
            "schema_version": "0.1.0",
            "event_id": self.EVENT_ID,
            "timestamp": "2026-10-14T12:48:02Z",
            "source_type": "nginx",
            "event_category": "web",
            "event_action": "http_request",
            "host": None,
            "user": None,
            "process": None,
            "src_ip": "192.0.2.10",
            "src_port": None,
            "dst_ip": None,
            "dst_port": 80,
            "http": {
                "method": "GET",
                "url_path": "/",
                "status_code": 200,
            },
            "source_fields": {"test": True},
            "raw_ref": {
                "source_id": "integration-test",
                "record_locator": "test:1",
            },
            "raw_event": {"test": True},
        })

    def create_detection(self):
        self.detection_repository.save({
            "schema_version": "0.1.0",
            "detection_id": self.DETECTION_ID,
            "rule_id": "integration-rule-001",
            "rule_version": "1.0.0",
            "detected_at": "2026-10-14T12:50:00Z",
            "detection_type": "test_detection",
            "severity": "medium",
            "confidence": 0.8,
            "reason": "Integration test detection",
            "event_ids": [self.EVENT_ID],
            "matched_fields": {"src_ip": "192.0.2.10"},
            "assessment": "suspicious_activity",
        })

    def create_incident(
        self,
        start_time="2026-10-14T12:48:02Z",
        end_time="2026-10-14T12:50:00Z",
    ):
        self.incident_repository.save({
            "schema_version": "0.1.0",
            "incident_id": self.INCIDENT_ID,
            "title": "Integration test incident",
            "status": "candidate",
            "start_time": start_time,
            "end_time": end_time,
            "severity": "medium",
            "confidence": 0.8,
            "event_ids": [self.EVENT_ID],
            "detection_ids": [self.DETECTION_ID],
            "correlation_reasons": [
                {
                    "reason_id": self.REASON_ID,
                    "description": "Integration test correlation",
                    "event_ids": [self.EVENT_ID],
                }
            ],
        })

    def test_detection_save_and_get(self):
        self.create_event()
        self.create_detection()

        stored = self.detection_repository.get_by_id(
            self.DETECTION_ID
        )

        self.assertIsNotNone(stored)
        self.assertEqual(stored["detection_id"], self.DETECTION_ID)
        self.assertEqual(stored["event_ids"], [self.EVENT_ID])
        self.assertEqual(stored["assessment"], "suspicious_activity")

    def test_incident_save_and_get_with_relationships(self):
        self.create_event()
        self.create_detection()
        self.create_incident()

        stored = self.incident_repository.get_by_id(
            self.INCIDENT_ID
        )

        self.assertIsNotNone(stored)
        self.assertEqual(stored["incident_id"], self.INCIDENT_ID)
        self.assertEqual(stored["event_ids"], [self.EVENT_ID])
        self.assertEqual(stored["detection_ids"], [self.DETECTION_ID])
        self.assertEqual(
            stored["correlation_reasons"][0]["reason_id"],
            self.REASON_ID,
        )
        self.assertEqual(
            stored["correlation_reasons"][0]["event_ids"],
            [self.EVENT_ID],
        )

    def test_incident_accepts_equal_start_and_end_time(self):
        self.create_event()
        self.create_detection()

        same_time = "2026-10-14T12:50:00Z"

        self.create_incident(
            start_time=same_time,
            end_time=same_time,
        )

        stored = self.incident_repository.get_by_id(
            self.INCIDENT_ID
        )

        self.assertIsNotNone(stored)
        self.assertEqual(stored["start_time"], same_time)
        self.assertEqual(stored["end_time"], same_time)

    def test_attack_path_save_and_get(self):
        self.create_event()
        self.create_detection()
        self.create_incident()

        nodes = [
            {
                "node_id": "node-001",
                "entity_type": "ip",
                "label": "192.0.2.10",
            },
            {
                "node_id": "node-002",
                "entity_type": "host",
                "label": "web-server",
            },
        ]

        edges = [
            {
                "edge_id": "edge-001",
                "from_node": "node-001",
                "to_node": "node-002",
                "relation": "connected_to",
                "evidence_kind": "inferred",
                "event_ids": [self.EVENT_ID],
                "reason_id": self.REASON_ID,
            }
        ]

        self.attack_path_repository.save(
            self.INCIDENT_ID,
            nodes,
            edges,
        )

        stored = self.attack_path_repository.get_by_incident_id(
            self.INCIDENT_ID
        )

        self.assertIsNotNone(stored)
        self.assertEqual(stored["nodes"], nodes)
        self.assertEqual(stored["edges"], edges)


if __name__ == "__main__":
    unittest.main()
