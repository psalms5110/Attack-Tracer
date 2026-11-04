
import json
import sys
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator


PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ingestion.event_identity import generate_event_id
from app.parsers.nginx import parse_nginx_line
from app.parsers.suricata import parse_suricata_line
from app.normalizers.common_event import (
    normalize_nginx,
    normalize_suricata,
)


NGINX_SAMPLE = (
    PROJECT_ROOT
    / "lab"
    / "samples"
    / "nginx"
    / "baseline-001.log"
)
SURICATA_SAMPLE = (
    PROJECT_ROOT
    / "lab"
    / "samples"
    / "suricata"
    / "baseline-001.jsonl"
)
SCHEMA_PATH = (
    PROJECT_ROOT
    / "docs"
    / "specs"
    / "schemas"
    / "common-event.schema.json"
)

with SCHEMA_PATH.open("r", encoding="utf-8") as file:
    COMMON_EVENT_SCHEMA = json.load(file)

Draft202012Validator.check_schema(COMMON_EVENT_SCHEMA)
VALIDATOR = Draft202012Validator(COMMON_EVENT_SCHEMA)


class TestBaselinePipeline(unittest.TestCase):

    def assert_valid_common_event(self, event):
        errors = sorted(
            VALIDATOR.iter_errors(event),
            key=lambda error: list(error.absolute_path),
        )
        messages = "\n".join(
            f"- {list(error.absolute_path)}: {error.message}"
            for error in errors
        )
        self.assertEqual(
            errors,
            [],
            f"Common Event schema validation failed:\n{messages}",
        )

    def test_nginx_baseline_pipeline(self):
        self.assertTrue(NGINX_SAMPLE.is_file(), str(NGINX_SAMPLE))

        lines = NGINX_SAMPLE.read_text(
            encoding="utf-8"
        ).splitlines()

        events = []
        source_id = "baseline-001-nginx"

        for line_number, line in enumerate(lines, start=1):
            if not line.strip():
                continue

            parsed = parse_nginx_line(line)
            record_locator = f"line:{line_number}"

            event = normalize_nginx(
                parsed,
                event_id=generate_event_id(source_id, record_locator),
                source_id=source_id,
                record_locator=record_locator,
            )

            self.assert_valid_common_event(event)
            events.append(event)

        self.assertEqual(len(events), 9)
        self.assertTrue(
            all(event["source_type"] == "nginx" for event in events)
        )

    def test_suricata_baseline_pipeline(self):
        self.assertTrue(SURICATA_SAMPLE.is_file(), str(SURICATA_SAMPLE))

        lines = SURICATA_SAMPLE.read_text(
            encoding="utf-8"
        ).splitlines()

        events = []
        source_id = "baseline-001-suricata"

        for line_number, line in enumerate(lines, start=1):
            if not line.strip():
                continue

            parsed = parse_suricata_line(line)
            record_locator = f"line:{line_number}"

            event = normalize_suricata(
                parsed,
                event_id=generate_event_id(source_id, record_locator),
                source_id=source_id,
                record_locator=record_locator,
            )

            self.assert_valid_common_event(event)
            events.append(event)

        self.assertEqual(len(events), 9)
        self.assertTrue(
            all(event["source_type"] == "suricata" for event in events)
        )

    def test_reprocessing_same_nginx_record_keeps_identity(self):
        self.assertTrue(NGINX_SAMPLE.is_file(), str(NGINX_SAMPLE))

        lines = NGINX_SAMPLE.read_text(
            encoding="utf-8"
        ).splitlines()

        first_record = next(
            (
                (line_number, line)
                for line_number, line in enumerate(lines, start=1)
                if line.strip()
            ),
            None,
        )
        self.assertIsNotNone(first_record)

        line_number, record = first_record
        source_id = "baseline-001-nginx"
        record_locator = f"line:{line_number}"

        first_parsed = parse_nginx_line(record)
        second_parsed = parse_nginx_line(record)

        first = normalize_nginx(
            first_parsed,
            event_id=generate_event_id(source_id, record_locator),
            source_id=source_id,
            record_locator=record_locator,
        )
        second = normalize_nginx(
            second_parsed,
            event_id=generate_event_id(source_id, record_locator),
            source_id=source_id,
            record_locator=record_locator,
        )

        self.assertEqual(first["event_id"], second["event_id"])
        self.assertEqual(first, second)
        self.assert_valid_common_event(first)


if __name__ == "__main__":
    unittest.main()
