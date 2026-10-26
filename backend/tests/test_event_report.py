
import json
import tempfile
import unittest
from pathlib import Path

from app.ingestion.event_report import write_event_report
from app.ingestion.pipeline import IngestionReport


class TestEventReport(unittest.TestCase):
    def test_writes_events_as_jsonl(self):
        report = IngestionReport(
            events=[
                {"event_id": "evt_test_1", "source_type": "nginx"},
                {"event_id": "evt_test_2", "source_type": "suricata"},
            ],
            errors=[],
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "events.jsonl"

            count = write_event_report(report, output_path)

            self.assertEqual(count, 2)

            lines = output_path.read_text(
                encoding="utf-8"
            ).splitlines()

            self.assertEqual(len(lines), 2)
            self.assertEqual(json.loads(lines[0]), report.events[0])
            self.assertEqual(json.loads(lines[1]), report.events[1])

    def test_does_not_overwrite_existing_file(self):
        report = IngestionReport(
            events=[{"event_id": "evt_test_1"}],
            errors=[],
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "events.jsonl"
            output_path.write_text("existing data\n", encoding="utf-8")

            with self.assertRaises(FileExistsError):
                write_event_report(report, output_path)

            self.assertEqual(
                output_path.read_text(encoding="utf-8"),
                "existing data\n",
            )

    def test_writes_empty_report(self):
        report = IngestionReport(events=[], errors=[])

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "events.jsonl"

            count = write_event_report(report, output_path)

            self.assertEqual(count, 0)
            self.assertEqual(
                output_path.read_text(encoding="utf-8"),
                "",
            )


if __name__ == "__main__":
    unittest.main()
