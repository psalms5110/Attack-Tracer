
"""Integration tests for the PostgreSQL EventRepository."""

import os
import unittest

from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError

from app.database import create_database_engine
from app.repositories.event_repository import EventFilters
from app.repositories.postgres import (
    PostgresEventRepository,
    events_table,
)


TEST_EVENT_IDS = [
    "test-postgres-001",
    "test-postgres-002",
    "test-postgres-003",
]


def make_event(
    event_id: str,
    timestamp: str,
    *,
    source_type: str = "nginx",
    src_ip: str | None = "192.0.2.10",
) -> dict[str, object]:
    """Create a complete Common Event-shaped test record."""
    return {
        "schema_version": "0.1.0",
        "event_id": event_id,
        "timestamp": timestamp,
        "source_type": source_type,
        "event_category": "web" if source_type == "nginx" else "network",
        "event_action": "http_request" if source_type == "nginx" else "flow",
        "host": None,
        "user": None,
        "process": None,
        "src_ip": src_ip,
        "src_port": None,
        "dst_ip": None,
        "dst_port": 80,
        "http": {
            "method": "GET",
            "url_path": "/",
            "status_code": 200,
        } if source_type == "nginx" else None,
        "source_fields": {"test": True},
        "raw_ref": {
            "source_id": "postgres-test",
            "record_locator": "test:1",
        },
        "raw_event": {"test": True},
    }


@unittest.skipUnless(
    os.getenv("RUN_POSTGRES_TESTS") == "1",
    "Set RUN_POSTGRES_TESTS=1 to run PostgreSQL integration tests.",
)
class TestPostgresEventRepository(unittest.TestCase):

    @classmethod
    def setUpClass(cls) -> None:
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
        cls.repository = PostgresEventRepository(cls.engine)
        cls.repository.create_tables()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.engine.dispose()

    def setUp(self) -> None:
        # Remove only this test file's records.
        with self.engine.begin() as connection:
            connection.execute(
                delete(events_table).where(
                    events_table.c.event_id.in_(TEST_EVENT_IDS)
                )
            )

    def tearDown(self) -> None:
        with self.engine.begin() as connection:
            connection.execute(
                delete(events_table).where(
                    events_table.c.event_id.in_(TEST_EVENT_IDS)
                )
            )

    def test_save_and_get_by_id(self) -> None:
        event = make_event(
            TEST_EVENT_IDS[0],
            "2026-10-14T12:48:02Z",
        )

        self.repository.save(event)

        stored = self.repository.get_by_id(TEST_EVENT_IDS[0])

        self.assertIsNotNone(stored)
        self.assertEqual(stored["event_id"], TEST_EVENT_IDS[0])
        self.assertEqual(stored["source_type"], "nginx")
        self.assertEqual(stored["http"]["url_path"], "/")
        self.assertIsNone(
            self.repository.get_by_id("missing-postgres-event")
        )

    def test_timestamp_is_normalized_to_utc(self) -> None:
        event = make_event(
            TEST_EVENT_IDS[0],
            "2026-10-14T21:48:02+09:00",
        )

        self.repository.save(event)

        stored = self.repository.get_by_id(TEST_EVENT_IDS[0])

        self.assertEqual(
            stored["timestamp"],
            "2026-10-14T12:48:02Z",
        )


    def test_list_events_filters_sorts_and_paginates(self) -> None:
        test_src_ip = "203.0.113.254"

        self.repository.save(
            make_event(
                TEST_EVENT_IDS[0],
                "2026-10-14T12:48:02Z",
                source_type="nginx",
                src_ip=test_src_ip,
            )
        )
        self.repository.save(
            make_event(
                TEST_EVENT_IDS[1],
                "2026-10-14T12:49:00Z",
                source_type="suricata",
                src_ip=test_src_ip,
            )
        )
        self.repository.save(
            make_event(
                TEST_EVENT_IDS[2],
                "2026-10-14T12:48:02Z",
                source_type="nginx",
                src_ip=test_src_ip,
            )
        )

        page, total = self.repository.list_events(
            filters=EventFilters(src_ip=test_src_ip),
            limit=2,
            offset=0,
        )

        self.assertEqual(total, 3)
        self.assertEqual(
            [event["event_id"] for event in page],
            [TEST_EVENT_IDS[1], TEST_EVENT_IDS[0]],
        )

        filtered, filtered_total = self.repository.list_events(
            filters=EventFilters(
                source_type="suricata",
                src_ip=test_src_ip,
            ),
            limit=20,
            offset=0,
        )

        self.assertEqual(filtered_total, 1)
        self.assertEqual(
            filtered[0]["event_id"],
            TEST_EVENT_IDS[1],
        )
        empty_page, empty_total = self.repository.list_events(
            filters=EventFilters(src_ip=test_src_ip),
            limit=2,
            offset=10,
        )

        self.assertEqual(empty_page, [])
        self.assertEqual(empty_total, 3)


    def test_rejects_duplicate_event_id(self) -> None:
        event = make_event(
            TEST_EVENT_IDS[0],
            "2026-10-14T12:48:02Z",
        )

        self.repository.save(event)

        with self.assertRaises(IntegrityError):
            self.repository.save(event)

        # 중복 저장 실패 후 최초 데이터가 보존되는지 확인한다.
        stored = self.repository.get_by_id(TEST_EVENT_IDS[0])

        self.assertIsNotNone(stored)
        self.assertEqual(stored["event_id"], TEST_EVENT_IDS[0])
        self.assertEqual(
            stored["timestamp"],
            "2026-10-14T12:48:02Z",
        )

    def test_rejects_timestamp_without_timezone(self) -> None:
        event = make_event(
            TEST_EVENT_IDS[0],
            "2026-10-14T12:48:02",
        )

        with self.assertRaisesRegex(ValueError, "timezone"):
            self.repository.save(event)

    def test_rejects_invalid_pagination(self) -> None:
        with self.assertRaises(ValueError):
            self.repository.list_events(
                filters=EventFilters(),
                limit=0,
                offset=0,
            )

        with self.assertRaises(ValueError):
            self.repository.list_events(
                filters=EventFilters(),
                limit=20,
                offset=-1,
            )

    def test_get_evidence_by_event_id(self) -> None:
        event = make_event(
            TEST_EVENT_IDS[0],
            "2026-10-14T12:48:02Z",
        )
        event["raw_event"] = {
            "request": "/login",
            "token": "sensitive-token",
            "status": 200,
        }

        self.repository.save(event)

        evidence = self.repository.get_evidence_by_event_id(
            TEST_EVENT_IDS[0]
        )

        self.assertIsNotNone(evidence)
        self.assertEqual(evidence["event_id"], TEST_EVENT_IDS[0])
        self.assertEqual(evidence["source_type"], "nginx")
        self.assertEqual(evidence["raw_ref"], event["raw_ref"])
        self.assertEqual(
            evidence["redacted_raw_event"]["token"],
            "[REDACTED]",
        )
        self.assertTrue(evidence["redacted"])

    def test_get_evidence_returns_none_for_missing_event(self) -> None:
        evidence = self.repository.get_evidence_by_event_id(
            "missing-evidence-event"
        )

        self.assertIsNone(evidence)

    def test_get_evidence_does_not_modify_stored_raw_event(self) -> None:
        original_raw_event = {
            "request": "/login",
            "token": "original-token",
        }

        event = make_event(
            TEST_EVENT_IDS[0],
            "2026-10-14T12:48:02Z",
        )
        event["raw_event"] = original_raw_event

        self.repository.save(event)

        evidence = self.repository.get_evidence_by_event_id(
            TEST_EVENT_IDS[0]
        )

        stored = self.repository.get_by_id(TEST_EVENT_IDS[0])

        self.assertTrue(evidence["redacted"])
        self.assertEqual(
            evidence["redacted_raw_event"]["token"],
            "[REDACTED]",
        )
        self.assertEqual(
            stored["raw_event"],
            original_raw_event,
        )

    def test_get_evidence_without_sensitive_data(self) -> None:
        event = make_event(
            TEST_EVENT_IDS[1],
            "2026-10-14T12:48:02Z",
        )
        event["raw_event"] = {
            "request": "/health",
            "status": 200,
        }

        self.repository.save(event)

        evidence = self.repository.get_evidence_by_event_id(
            TEST_EVENT_IDS[1]
        )

        self.assertIsNotNone(evidence)
        self.assertEqual(
            evidence["redacted_raw_event"],
            {"request": "/health", "status": 200},
        )
        self.assertFalse(evidence["redacted"])

    def test_get_evidence_with_null_raw_event(self) -> None:
        event = make_event(
            TEST_EVENT_IDS[2],
            "2026-10-14T12:48:02Z",
        )
        event["raw_event"] = None

        self.repository.save(event)

        evidence = self.repository.get_evidence_by_event_id(
            TEST_EVENT_IDS[2]
        )

        self.assertIsNotNone(evidence)
        self.assertIsNone(evidence["redacted_raw_event"])
        self.assertFalse(evidence["redacted"])


if __name__ == "__main__":
    unittest.main()
