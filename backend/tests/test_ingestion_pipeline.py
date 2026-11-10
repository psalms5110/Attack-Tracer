
import json
import sys
import tempfile
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator
from app.ingestion.event_identity import generate_event_id
from app.normalizers.sanitization import sanitize_raw_event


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

def assert_raw_evidence_matches_source(test_case, event):
    """raw_ref가 실제 원본 파일의 해당 줄과 일치하는지 검증한다."""
    raw_ref = event["raw_ref"]
    locator = raw_ref["record_locator"]

    file_reference, line_reference = locator.rsplit("#L", 1)
    line_number = int(line_reference)

    source_path = (PROJECT_ROOT / file_reference).resolve()

    # 원본 파일이 프로젝트 외부를 가리키지 않는지 확인
    source_path.relative_to(PROJECT_ROOT.resolve())

    test_case.assertTrue(source_path.is_file())

    source_lines = source_path.read_text(
        encoding="utf-8"
    ).splitlines()

    test_case.assertGreaterEqual(line_number, 1)
    test_case.assertLessEqual(line_number, len(source_lines))

    original_line = source_lines[line_number - 1]

    # Nginx는 원본 문자열, Suricata는 JSON 객체로 비교
    if event["source_type"] == "nginx":
        expected_raw_event = sanitize_raw_event(original_line)
    elif event["source_type"] == "suricata":
        expected_raw_event = sanitize_raw_event(
            json.loads(original_line)
        )
    else:
        test_case.fail(
            f"지원하지 않는 source_type: {event['source_type']}"
        )

    test_case.assertEqual(
        event["raw_event"],
        expected_raw_event,
    )


class TestIngestionPipeline(unittest.TestCase):

    def test_ingest_nginx_baseline_file(self):
        report = ingest_nginx_file(
            NGINX_SAMPLE,
            source_id="baseline-001-nginx",
        )

        self.assertEqual(
            report.events[0]["raw_ref"]["record_locator"],
            "lab/samples/nginx/baseline-001.log#L1",
        )

        self.assertEqual(
            report.events[0]["event_id"],
            generate_event_id("baseline-001-nginx", "line:1"),
        )

        for event in report.events:
            self.assertEqual(event["source_type"], "nginx")
            VALIDATOR.validate(event)
            assert_raw_evidence_matches_source(self, event)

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

        self.assertEqual(
            report.events[0]["raw_ref"]["record_locator"],
            "lab/samples/suricata/baseline-001.jsonl#L1",
        )

        self.assertEqual(
            report.events[0]["event_id"],
            generate_event_id("baseline-001-suricata", "line:1"),
        )

        for event in report.events:
            self.assertEqual(event["source_type"], "suricata")
            VALIDATOR.validate(event)
            assert_raw_evidence_matches_source(self, event)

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
        self.assertEqual(error.record_locator, "mixed.log#L2")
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
        self.assertEqual(error.record_locator, "mixed.jsonl#L2")
        self.assertEqual(error.error_type, "SuricataParseError")
        self.assertEqual(error.raw_record, invalid_line)
        self.assertTrue(error.error_message)

        for event in report.events:
            VALIDATOR.validate(event)

    def test_external_nginx_file_does_not_expose_absolute_path(self):
        source_lines = NGINX_SAMPLE.read_text(
            encoding="utf-8"
        ).splitlines()
        valid_line = next(
            line for line in source_lines if line.strip()
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            test_file = Path(temp_dir) / "external-nginx.log"
            test_file.write_text(
                valid_line + "\n",
                encoding="utf-8",
            )

            report = ingest_nginx_file(
                test_file,
                source_id="external-nginx-test",
            )

            self.assertEqual(len(report.events), 1)

            event = report.events[0]
            locator = event["raw_ref"]["record_locator"]

            # 외부 파일은 파일명과 줄 번호만 노출해야 한다.
            self.assertEqual(
                locator,
                "external-nginx.log#L1",
            )

            # 절대 경로 및 임시 디렉터리 경로가 노출되지 않아야 한다.
            self.assertNotIn(temp_dir, locator)
            self.assertNotIn(str(test_file.resolve()), locator)

            # Event ID는 기존 line:<번호> 규칙을 유지해야 한다.
            self.assertEqual(
                event["event_id"],
                generate_event_id(
                    "external-nginx-test",
                    "line:1",
                ),
            )

            VALIDATOR.validate(event)


if __name__ == "__main__":
    unittest.main()
