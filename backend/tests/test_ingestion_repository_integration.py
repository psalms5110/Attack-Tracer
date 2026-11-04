
import unittest
from pathlib import Path

from app.ingestion.pipeline import (
    ingest_nginx_file,
    ingest_suricata_file,
)
from app.repositories.event_repository import EventFilters
from app.repositories.in_memory import InMemoryEventRepository


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class TestIngestionRepositoryIntegration(unittest.TestCase):
    def setUp(self) -> None:
        self.repository = InMemoryEventRepository()

    def test_nginx_events_can_be_stored_and_queried(self) -> None:
        report = ingest_nginx_file(
            PROJECT_ROOT / "lab/samples/nginx/baseline-001.log",
            source_id="baseline-001-nginx",
        )

        self.assertEqual(len(report.events), 9)
        self.assertEqual(report.errors, [])

        for event in report.events:
            self.repository.save(event)

        page, total = self.repository.list_events(
            filters=EventFilters(source_type="nginx"),
            limit=20,
            offset=0,
        )

        self.assertEqual(total, 9)
        self.assertEqual(len(page), 9)
        self.assertTrue(
            all(event["source_type"] == "nginx" for event in page)
        )

    def test_suricata_events_can_be_stored_and_queried(self) -> None:
        report = ingest_suricata_file(
            PROJECT_ROOT / "lab/samples/suricata/baseline-001.jsonl",
            source_id="baseline-001-suricata",
        )

        self.assertEqual(len(report.events), 9)
        self.assertEqual(report.errors, [])

        for event in report.events:
            self.repository.save(event)

        page, total = self.repository.list_events(
            filters=EventFilters(source_type="suricata"),
            limit=20,
            offset=0,
        )

        self.assertEqual(total, 9)
        self.assertEqual(len(page), 9)
        self.assertTrue(
            all(event["source_type"] == "suricata" for event in page)
        )


if __name__ == "__main__":
    unittest.main()
