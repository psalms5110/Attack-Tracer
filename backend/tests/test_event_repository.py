
from asyncio import events
import unittest
from datetime import datetime, timezone

from app.repositories.event_repository import EventFilters
from app.repositories.in_memory import InMemoryEventRepository


def make_event(
    event_id: str,
    timestamp: str,
    *,
    source_type: str = "nginx",
    src_ip: str | None = "192.0.2.10",
) -> dict[str, object]:
    return {
        "event_id": event_id,
        "timestamp": timestamp,
        "source_type": source_type,
        "src_ip": src_ip,
    }


class TestInMemoryEventRepository(unittest.TestCase):
    def setUp(self) -> None:
        self.repository = InMemoryEventRepository()

    def test_save_and_get_by_id(self) -> None:
        event = make_event("evt-001", "2026-10-14T12:48:02Z")

        self.repository.save(event)

        self.assertEqual(
            self.repository.get_by_id("evt-001"),
            event,
        )
        self.assertIsNone(self.repository.get_by_id("missing"))

    def test_list_events_sorts_and_paginates(self) -> None:
        self.repository.save(
            make_event("evt-b", "2026-10-14T12:48:02Z")
        )
        self.repository.save(
            make_event("evt-c", "2026-10-14T12:49:00Z")
        )
        self.repository.save(
            make_event("evt-a", "2026-10-14T12:48:02Z")
        )

        page, total = self.repository.list_events(
            filters=EventFilters(),
            limit=2,
            offset=0,
        )

        self.assertEqual(
            [event["event_id"] for event in page],
            ["evt-c", "evt-a"],
        )
        self.assertEqual(total, 3)

        second_page, second_total = self.repository.list_events(
            filters=EventFilters(),
            limit=2,
            offset=2,
        )

        self.assertEqual(
            [event["event_id"] for event in second_page],
            ["evt-b"],
        )
        self.assertEqual(second_total, 3)
        empty_page, empty_total = self.repository.list_events(
            filters=EventFilters(),
            limit=2,
            offset=10,
        )

        self.assertEqual(empty_page, [])
        self.assertEqual(empty_total, 3)

    def test_filters_by_source_type_and_ip(self) -> None:
        self.repository.save(
            make_event(
                "evt-nginx",
                "2026-10-14T12:48:02Z",
                source_type="nginx",
                src_ip="192.0.2.10",
            )
        )
        self.repository.save(
            make_event(
                "evt-suricata",
                "2026-10-14T12:48:03Z",
                source_type="suricata",
                src_ip="198.51.100.20",
            )
        )

        page, total = self.repository.list_events(
            filters=EventFilters(
                source_type="suricata",
                src_ip="198.51.100.20",
            ),
            limit=20,
            offset=0,
        )

        self.assertEqual(total, 1)
        self.assertEqual(page[0]["event_id"], "evt-suricata")

    def test_filters_by_timestamp_range(self) -> None:
        self.repository.save(
            make_event("evt-before", "2026-10-14T12:00:00Z")
        )
        self.repository.save(
            make_event("evt-inside", "2026-10-14T12:30:00Z")
        )
        self.repository.save(
            make_event("evt-after", "2026-10-14T13:00:00Z")
        )

        page, total = self.repository.list_events(
            filters=EventFilters(
                timestamp_from=datetime(
                    2026, 10, 14, 12, 15, tzinfo=timezone.utc
                ),
                timestamp_to=datetime(
                    2026, 10, 14, 12, 45, tzinfo=timezone.utc
                ),
            ),
            limit=20,
            offset=0,
        )

        self.assertEqual(total, 1)
        self.assertEqual(page[0]["event_id"], "evt-inside")

    def test_rejects_duplicate_id_in_development_adapter(self) -> None:
        event = make_event("evt-001", "2026-10-14T12:48:02Z")
        self.repository.save(event)

        with self.assertRaisesRegex(ValueError, "already exists"):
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
    def test_saved_event_is_independent_of_original_nested_data(self) -> None:
        event = make_event("evt-001", "2026-10-14T12:48:02Z")
        event["http"] = {"url_path": "/original"}

        self.repository.save(event)

        event["http"]["url_path"] = "/modified"

        stored = self.repository.get_by_id("evt-001")
        self.assertEqual(stored["http"]["url_path"], "/original")


    def test_returned_event_cannot_mutate_stored_nested_data(self) -> None:
        event = make_event("evt-001", "2026-10-14T12:48:02Z")
        event["http"] = {"url_path": "/original"}
        self.repository.save(event)

        returned = self.repository.get_by_id("evt-001")
        returned["http"]["url_path"] = "/modified"

        stored = self.repository.get_by_id("evt-001")
        self.assertEqual(stored["http"]["url_path"], "/original")


    def test_list_events_filters_by_host(self) -> None:
        event1 = make_event(
            "host-test-001",
            "2026-10-14T12:48:02Z",
        )
        event1["host"] = "web-server-01"

        event2 = make_event(
            "host-test-002",
            "2026-10-14T12:49:02Z",
        )
        event2["host"] = "db-server-01"

        self.repository.save(event1)
        self.repository.save(event2)

        events, total = self.repository.list_events(
            filters=EventFilters(host="web-server-01"),
            limit=20,
            offset=0,
        )

        self.assertEqual(total, 1)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["event_id"], "host-test-001")


if __name__ == "__main__":
    unittest.main()
