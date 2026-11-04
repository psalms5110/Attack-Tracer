
import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

from app.ingestion.pipeline import (
    ingest_nginx_file,
    ingest_suricata_file,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = (
    PROJECT_ROOT
    / "docs/specs/schemas/common-event.schema.json"
)


with SCHEMA_PATH.open("r", encoding="utf-8") as file:
    COMMON_EVENT_SCHEMA = json.load(file)

Draft202012Validator.check_schema(COMMON_EVENT_SCHEMA)
VALIDATOR = Draft202012Validator(COMMON_EVENT_SCHEMA)


class TestSampleNormalizationContract(unittest.TestCase):
    def assert_events_match_contract(
        self,
        events: list[dict],
        expected_source_type: str,
    ) -> None:
        self.assertEqual(len(events), 9)

        event_ids = set()

        for index, event in enumerate(events):
            with self.subTest(
                source=expected_source_type,
                event_index=index,
            ):
                errors = sorted(
                    VALIDATOR.iter_errors(event),
                    key=lambda error: list(error.path),
                )

                self.assertEqual(
                    errors,
                    [],
                    msg="\n".join(
                        error.message for error in errors
                    ),
                )

                self.assertEqual(
                    event["source_type"],
                    expected_source_type,
                )

                self.assertNotIn(
                    event["event_id"],
                    event_ids,
                    msg="event_id가 중복되었습니다.",
                )
                event_ids.add(event["event_id"])

                self.assertTrue(event["raw_ref"]["source_id"])
                self.assertTrue(event["raw_ref"]["record_locator"])

                if event["event_action"] == "http_request":
                    self.assertIsNotNone(event["http"])

    def test_real_nginx_samples_match_common_event_schema(self):
        report = ingest_nginx_file(
            PROJECT_ROOT / "lab/samples/nginx/baseline-001.log",
            source_id="baseline-001-nginx",
        )

        self.assertEqual(report.errors, [])
        self.assert_events_match_contract(
            report.events,
            expected_source_type="nginx",
        )

        # Nginx Access Log만으로 목적지 IP를 확인했다고
        # 단정하지 않는다.
        for event in report.events:
            self.assertIsNone(event["dst_ip"])

    def test_real_suricata_samples_match_common_event_schema(self):
        report = ingest_suricata_file(
            PROJECT_ROOT / "lab/samples/suricata/baseline-001.jsonl",
            source_id="baseline-001-suricata",
        )

        self.assertEqual(report.errors, [])
        self.assert_events_match_contract(
            report.events,
            expected_source_type="suricata",
        )


if __name__ == "__main__":
    unittest.main()
