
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

    MULTI_EVENT_IDS = (
        "integration-event-002",
        "integration-event-003",
    )
    MULTI_DETECTION_IDS = (
        "integration-detection-002",
        "integration-detection-003",
    )
    MULTI_REASON_ID = "integration-reason-002"
    MULTI_INCIDENT_ID = "integration-incident-002"

    @classmethod
    def setUpClass(cls):
        expected_config = {
            "DB_NAME": "capstone_test_db",
            "DB_HOST": ("localhost", "127.0.0.1"),
            "DB_PORT": "5432",
        }

        actual_name = os.getenv("DB_NAME")
        actual_host = os.getenv("DB_HOST")
        actual_port = os.getenv("DB_PORT")

        if actual_name != expected_config["DB_NAME"]:
            raise RuntimeError(
                "PostgreSQL integration tests require "
                "DB_NAME=capstone_test_db."
            )

        if actual_host not in expected_config["DB_HOST"]:
            raise RuntimeError(
                "PostgreSQL integration tests require "
                "DB_HOST=localhost or 127.0.0.1."
            )

        if actual_port != expected_config["DB_PORT"]:
            raise RuntimeError(
                "PostgreSQL integration tests require DB_PORT=5432."
            )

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
        event_ids = (self.EVENT_ID, *self.MULTI_EVENT_IDS)
        detection_ids = (self.DETECTION_ID, *self.MULTI_DETECTION_IDS)
        reason_ids = (self.REASON_ID, self.MULTI_REASON_ID)
        incident_ids = (self.INCIDENT_ID, self.MULTI_INCIDENT_ID)

        with self.engine.begin() as connection:
            connection.execute(
                delete(correlation_reason_events_table).where(
                    correlation_reason_events_table.c.reason_id.in_(
                        reason_ids
                    )
                )
            )
            connection.execute(
                delete(incident_attack_paths_table).where(
                    incident_attack_paths_table.c.incident_id.in_(
                        incident_ids
                    )
                )
            )
            connection.execute(
                delete(incident_detections_table).where(
                    incident_detections_table.c.incident_id.in_(
                        incident_ids
                    )
                )
            )
            connection.execute(
                delete(incident_events_table).where(
                    incident_events_table.c.incident_id.in_(
                        incident_ids
                    )
                )
            )
            connection.execute(
                delete(correlation_reasons_table).where(
                    correlation_reasons_table.c.reason_id.in_(
                        reason_ids
                    )
                )
            )
            connection.execute(
                delete(detection_events_table).where(
                    detection_events_table.c.detection_id.in_(
                        detection_ids
                    )
                )
            )
            connection.execute(
                delete(incidents_table).where(
                    incidents_table.c.incident_id.in_(incident_ids)
                )
            )
            connection.execute(
                delete(detections_table).where(
                    detections_table.c.detection_id.in_(detection_ids)
                )
            )
            connection.execute(
                delete(events_table).where(
                    events_table.c.event_id.in_(event_ids)
                )
            )

    def setUp(self):
        self.clean_records()

    def tearDown(self):
        self.clean_records()

    def create_event(
        self,
        event_id=None,
        source_type="nginx",
        timestamp="2026-10-14T12:48:02Z",
        src_ip="192.0.2.10",
    ):
        event_id = event_id or self.EVENT_ID

        self.event_repository.save({
            "schema_version": "0.1.0",
            "event_id": event_id,
            "timestamp": timestamp,
            "source_type": source_type,
            "event_category": "web",
            "event_action": "http_request",
            "host": None,
            "user": None,
            "process": None,
            "src_ip": src_ip,
            "src_port": None,
            "dst_ip": None,
            "dst_port": 80,
            "http": {
                "method": "GET",
                "url_path": "/vulnerabilities/sqli/",
                "status_code": 200,
            },
            "source_fields": {"test": True},
            "raw_ref": {
                "source_id": "integration-test",
                "record_locator": f"test:{event_id}",
            },
            "raw_event": {"test": True},
        })

    def create_detection(
        self,
        detection_id=None,
        event_ids=None,
        detected_at="2026-10-14T12:50:00Z",
    ):
        detection_id = detection_id or self.DETECTION_ID
        event_ids = event_ids or [self.EVENT_ID]

        self.detection_repository.save({
            "schema_version": "0.1.0",
            "detection_id": detection_id,
            "rule_id": "integration-rule-001",
            "rule_version": "1.0.0",
            "detected_at": detected_at,
            "detection_type": "test_detection",
            "severity": "medium",
            "confidence": 0.8,
            "reason": "Integration test detection",
            "event_ids": event_ids,
            "matched_fields": {"src_ip": "192.0.2.10"},
            "assessment": "suspicious_activity",
        })

    def create_incident(
        self,
        start_time="2026-10-14T12:48:02Z",
        end_time="2026-10-14T12:50:00Z",
        incident_id=None,
        event_ids=None,
        detection_ids=None,
        reason_id=None,
        reason_event_ids=None,
    ):
        incident_id = incident_id or self.INCIDENT_ID
        event_ids = event_ids or [self.EVENT_ID]
        detection_ids = detection_ids or [self.DETECTION_ID]
        reason_id = reason_id or self.REASON_ID
        reason_event_ids = reason_event_ids or [self.EVENT_ID]

        self.incident_repository.save({
            "schema_version": "0.1.0",
            "incident_id": incident_id,
            "title": "Integration test incident",
            "status": "candidate",
            "start_time": start_time,
            "end_time": end_time,
            "severity": "medium",
            "confidence": 0.8,
            "event_ids": event_ids,
            "detection_ids": detection_ids,
            "correlation_reasons": [
                {
                    "reason_id": reason_id,
                    "description": "Integration test correlation",
                    "event_ids": reason_event_ids,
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

    def test_two_event_inferred_attack_path_traceability(self):
        event_ids = list(self.MULTI_EVENT_IDS)
        detection_ids = list(self.MULTI_DETECTION_IDS)

        # 1. 서로 다른 출처의 Event 2건 저장
        self.create_event(
            event_id=event_ids[0],
            source_type="nginx",
            timestamp="2026-10-14T12:48:02Z",
            src_ip="192.0.2.10",
        )
        self.create_event(
            event_id=event_ids[1],
            source_type="suricata",
            timestamp="2026-10-14T12:48:03Z",
            src_ip="192.0.2.10",
        )

        # 2. 각 Event를 참조하는 Detection 2건 저장
        self.create_detection(
            detection_id=detection_ids[0],
            event_ids=[event_ids[0]],
            detected_at="2026-10-14T12:50:00Z",
        )
        self.create_detection(
            detection_id=detection_ids[1],
            event_ids=[event_ids[1]],
            detected_at="2026-10-14T12:50:01Z",
        )

        # 3. 두 Event와 두 Detection을 연결하는 Incident 저장
        self.create_incident(
            incident_id=self.MULTI_INCIDENT_ID,
            start_time="2026-10-14T12:48:02Z",
            end_time="2026-10-14T12:50:01Z",
            event_ids=event_ids,
            detection_ids=detection_ids,
            reason_id=self.MULTI_REASON_ID,
            reason_event_ids=event_ids,
        )

        # 4. Incident 재조회 및 연결 관계 확인
        stored_incident = self.incident_repository.get_by_id(
            self.MULTI_INCIDENT_ID
        )

        self.assertIsNotNone(stored_incident)
        self.assertCountEqual(stored_incident["event_ids"], event_ids)
        self.assertCountEqual(
            stored_incident["detection_ids"],
            detection_ids,
        )
        self.assertEqual(
            stored_incident["correlation_reasons"][0]["reason_id"],
            self.MULTI_REASON_ID,
        )
        self.assertCountEqual(
            stored_incident["correlation_reasons"][0]["event_ids"],
            event_ids,
        )

        # 5. 두 Event를 근거로 하는 inferred Attack Path 저장
        nodes = [
            {
                "node_id": "node-client",
                "entity_type": "ip",
                "label": "192.0.2.10",
            },
            {
                "node_id": "node-web",
                "entity_type": "service",
                "label": "DVWA HTTP",
            },
        ]

        edges = [
            {
                "edge_id": "edge-inferred-001",
                "from_node": "node-client",
                "to_node": "node-web",
                "relation": "http_request",
                "evidence_kind": "inferred",
                "event_ids": event_ids,
                "reason_id": self.MULTI_REASON_ID,
            }
        ]

        self.attack_path_repository.save(
            self.MULTI_INCIDENT_ID,
            nodes,
            edges,
        )

        # 6. Attack Path 재조회 및 추적 관계 확인
        stored_path = self.attack_path_repository.get_by_incident_id(
            self.MULTI_INCIDENT_ID
        )

        self.assertIsNotNone(stored_path)
        self.assertEqual(stored_path["nodes"], nodes)
        self.assertEqual(stored_path["edges"], edges)
        self.assertEqual(
            stored_path["edges"][0]["evidence_kind"],
            "inferred",
        )
        self.assertCountEqual(
            stored_path["edges"][0]["event_ids"],
            event_ids,
        )
        self.assertEqual(
            stored_path["edges"][0]["reason_id"],
            self.MULTI_REASON_ID,
        )


if __name__ == "__main__":
    unittest.main()
