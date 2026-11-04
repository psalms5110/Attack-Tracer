
import json
import sys
import tempfile
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator


PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ingestion.pipeline import (
    ingest_nginx_file,
    ingest_suricata_file,
)
from app.parsers.nginx import parse_nginx_line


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

VALIDATOR = Draft202012Validator(COMMON_EVENT_SCHEMA)


class TestIngestionPipeline(unittest.TestCase):

    def test_ingest_nginx_baseline_file(self):
        report = ingest_nginx_file(
            NGINX_SAMPLE,
            source_id="baseline-001-nginx",
        )

        self.assertEqual(len(report.events), 9)
        self.assertEqual(report.errors, [])

        for event in report.events:
            self.assertEqual(event["source_type"], "nginx")
            VALIDATOR.validate(event)

        repeated = ingest_nginx_file(
            NGINX_SAMPLE,
            source_id="baseline-001-nginx",
        )

        self.assertEqual(report.events, repeated.events)
        self.assertEqual(report.errors, repeated.errors)

    def test_ingest_suricata_baseline_file(self):
        report = ingest_suricata_file(
            SURICATA_SAMPLE,
            source_id="baseline-001-suricata",
        )

        self.assertEqual(len(report.events), 9)
        self.assertEqual(report.errors, [])

        for event in report.events:
            self.assertEqual(event["source_type"], "suricata")
            VALIDATOR.validate(event)

        repeated = ingest_suricata_file(
            SURICATA_SAMPLE,
            source_id="baseline-001-suricata",
        )

        self.assertEqual(report.events, repeated.events)
        self.assertEqual(report.errors, repeated.errors)

    def test_nginx_continues_after_invalid_record(self):
        source_lines = NGINX_SAMPLE.read_text(
            encoding="utf-8"
        ).splitlines()
        valid_lines = [line for line in source_lines if line.strip()]

        self.assertGreaterEqual(len(valid_lines), 2)

        # Confirm that the selected source lines are valid before using them.
        parse_nginx_line(valid_lines[0])
        parse_nginx_line(valid_lines[1])

        invalid_line = "this is not a valid nginx log line"

        with tempfile.TemporaryDirectory() as temp_dir:
            test_file = Path(temp_dir) / "mixed.log"
            test_file.write_text(
                "\n".join(
                    [valid_lines[0], invalid_line, valid_lines[1]]
                ) + "\n",
                encoding="utf-8",
            )

            report = ingest_nginx_file(
                test_file,
                source_id="test-mixed-nginx",
            )

        self.assertEqual(len(report.events), 2)
        self.assertEqual(len(report.errors), 1)

        error = report.errors[0]
        self.assertEqual(error.source_id, "test-mixed-nginx")
        self.assertEqual(error.record_locator, "line:2")
        self.assertEqual(error.error_type, "LogParseError")
        self.assertEqual(error.raw_record, invalid_line)
        self.assertTrue(error.error_message)

        for event in report.events:
            VALIDATOR.validate(event)

    def test_suricata_continues_after_invalid_record(self):
        source_lines = SURICATA_SAMPLE.read_text(
            encoding="utf-8"
        ).splitlines()
        valid_lines = [line for line in source_lines if line.strip()]

        self.assertGreaterEqual(len(valid_lines), 2)

        invalid_line = '{"timestamp": '

        with tempfile.TemporaryDirectory() as temp_dir:
            test_file = Path(temp_dir) / "mixed.jsonl"
            test_file.write_text(
                "\n".join(
                    [valid_lines[0], invalid_line, valid_lines[1]]
                ) + "\n",
                encoding="utf-8",
            )

            report = ingest_suricata_file(
                test_file,
                source_id="test-mixed-suricata",
            )

        self.assertEqual(len(report.events), 2)
        self.assertEqual(len(report.errors), 1)

        error = report.errors[0]
        self.assertEqual(error.source_id, "test-mixed-suricata")
        self.assertEqual(error.record_locator, "line:2")
        self.assertEqual(error.error_type, "SuricataParseError")
        self.assertEqual(error.raw_record, invalid_line)
        self.assertTrue(error.error_message)

        for event in report.events:
            VALIDATOR.validate(event)


if __name__ == "__main__":
    unittest.main()
