"""DET-002 unit, contract, negative, and real BASE-001 regression tests."""

from __future__ import annotations

import contextlib
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "detection-correlation"))
sys.path.insert(0, str(ROOT / "backend"))

from detection_engine.cli import main
from detection_engine.rules import detect_det002, detect_events

UTC_TEST_TIME = datetime(2026, 11, 4, 1, 2, 3, tzinfo=timezone.utc)


def sample_event() -> dict:
    path = ROOT / "docs/specs/examples/synthetic-web-event.json"
    return json.loads(path.read_text(encoding="utf-8"))


class TestDet002(unittest.TestCase):
    def test_synthetic_sqli_attempt_matches(self):
        detection = detect_det002(sample_event(), detected_at=UTC_TEST_TIME)
        self.assertIsNotNone(detection)
        self.assertEqual(detection["rule_id"], "DET-002")
        self.assertEqual(detection["event_ids"], ["evt_synthetic_web_001"])
        self.assertEqual(detection["detected_at"], "2026-11-04T01:02:03.000000Z")
        self.assertEqual(detection["assessment"], "suspicious_activity")
        self.assertIsNone(detection["confidence"])

    def test_normal_id_is_not_flagged(self):
        event = sample_event()
        event["http"]["url_path"] = "/vulnerabilities/sqli/?id=1&Submit=Submit"
        self.assertIsNone(detect_det002(event))

    def test_page_visit_is_not_flagged(self):
        event = sample_event()
        event["http"]["url_path"] = "/vulnerabilities/sqli/"
        self.assertIsNone(detect_det002(event))

    def test_unrelated_query_is_not_flagged(self):
        event = sample_event()
        event["http"]["url_path"] = "/login.php?id=1%27"
        self.assertIsNone(detect_det002(event))

    def test_other_parameter_is_not_flagged(self):
        event = sample_event()
        event["http"]["url_path"] = "/vulnerabilities/sqli/?name=O%27Reilly&id=1"
        self.assertIsNone(detect_det002(event))

    def test_post_without_body_does_not_claim_detection(self):
        event = sample_event()
        event["http"]["method"] = "POST"
        self.assertIsNone(detect_det002(event))

    def test_non_web_event_is_not_flagged(self):
        event = sample_event()
        event["source_type"] = "auditd"
        event["event_category"] = "host"
        event["event_action"] = "process_exec"
        event["http"] = None
        self.assertIsNone(detect_det002(event))

    def test_benign_looking_apostrophe_is_still_flagged_as_suspicious(self):
        # Synthetic benign-labelled example: this is a known heuristic limitation,
        # NOT evidence of a false-positive rate measured in real traffic.
        event = sample_event()
        event["http"]["url_path"] = "/vulnerabilities/sqli/?id=O%27Reilly"
        result = detect_det002(event, detected_at=UTC_TEST_TIME)
        self.assertIsNotNone(result)
        self.assertEqual(result["assessment"], "suspicious_activity")
        self.assertEqual(result["severity"], "low")
        self.assertIsNone(result["confidence"])
        self.assertNotIn("O%27Reilly", json.dumps(result))

    def test_quote_free_sqli_shaped_input_is_outside_rule_scope(self):
        # Synthetic pattern only. This does not establish that an exploit
        # succeeded or quantify a real-world false-negative rate.
        event = sample_event()
        event["http"]["url_path"] = (
            "/vulnerabilities/sqli/?id=1%20OR%201%3D1&Submit=Submit"
        )
        self.assertIsNone(detect_det002(event))

    def test_double_encoded_quote_is_outside_single_decode_scope(self):
        event = sample_event()
        event["http"]["url_path"] = "/vulnerabilities/sqli/?id=1%2527"
        self.assertIsNone(detect_det002(event))

    def test_literal_quote_and_percent_encoded_quote_both_match(self):
        event = sample_event()
        for query in ("?id=1'", "?id=1%27", "?id=1%27&id=2"):
            with self.subTest(query=query):
                event["http"]["url_path"] = "/vulnerabilities/sqli/" + query
                self.assertIsNotNone(detect_det002(event))

    def test_malformed_source_type_does_not_abort_batch(self):
        valid = sample_event()
        for source in ([], {}, ["nginx"], {"source": "nginx"}, None, True, 7):
            with self.subTest(source=source):
                malformed = dict(valid, source_type=source)
                self.assertIsNone(detect_det002(malformed, detected_at=UTC_TEST_TIME))
                self.assertEqual(
                    detect_events([malformed, valid], detected_at=UTC_TEST_TIME),
                    [detect_det002(valid, detected_at=UTC_TEST_TIME)],
                )

    def test_literal_ascii_controls_and_spaces_cannot_rewrite_request_target(self):
        original = sample_event()
        route = original["http"]["url_path"]
        for char in ("\t", "\n", "\r", "\x00", "\x1f", "\x7f", " "):
            for position in (0, 4, len(route)):
                with self.subTest(char=repr(char), position=position):
                    event = sample_event()
                    event["http"]["url_path"] = route[:position] + char + route[position:]
                    self.assertIsNone(detect_det002(event, detected_at=UTC_TEST_TIME))
        self.assertIsNotNone(detect_det002(original, detected_at=UTC_TEST_TIME))

    def test_percent_encoded_space_remains_query_data(self):
        event = sample_event()
        event["http"]["url_path"] = "/vulnerabilities/sqli/?id=O%20Reilly%27"
        result = detect_det002(event, detected_at=UTC_TEST_TIME)
        self.assertIsNotNone(result)
        self.assertEqual(result["assessment"], "suspicious_activity")
        self.assertNotIn("Reilly", json.dumps(result))

    def test_parameter_name_is_case_sensitive(self):
        event = sample_event()
        event["http"]["url_path"] = "/vulnerabilities/sqli/?ID=1%27"
        self.assertIsNone(detect_det002(event))

    def test_http_event_action_is_required_even_for_matching_url(self):
        event = sample_event()
        event["event_action"] = "access_log"
        self.assertIsNone(detect_det002(event))

    def test_same_event_has_stable_detection_id(self):
        a = detect_det002(sample_event(), detected_at=UTC_TEST_TIME)
        b = detect_det002(sample_event(), detected_at=datetime.now(timezone.utc))
        self.assertEqual(a["detection_id"], b["detection_id"])
        self.assertNotEqual(a["detected_at"], b["detected_at"])

    def test_matching_event_rejects_invalid_identity_text(self):
        for bad in ("", " ", " event", "event ", "a\x00b", "\ud800", "\udfff", None, 7):
            with self.subTest(identity=repr(bad)):
                event = dict(sample_event(), event_id=bad)
                with self.assertRaisesRegex(ValueError, "valid event_id"):
                    detect_det002(event, detected_at=UTC_TEST_TIME)

    def test_matching_unicode_identity_is_preserved(self):
        event = dict(sample_event(), event_id="evt_관측_α")
        first = detect_det002(event, detected_at=UTC_TEST_TIME)
        second = detect_det002(event, detected_at=UTC_TEST_TIME)
        self.assertEqual(first["event_ids"], ["evt_관측_α"])
        self.assertEqual(first, second)

    def test_different_event_ids_produce_different_detection_ids(self):
        a = sample_event()
        b = sample_event()
        b["event_id"] = "evt_another"
        self.assertNotEqual(
            detect_det002(a)["detection_id"], detect_det002(b)["detection_id"]
        )

    def test_sensitive_query_is_not_copied_into_detection(self):
        event = sample_event()
        event["http"]["url_path"] = (
            "/vulnerabilities/sqli/?id=1%27&token=not-for-output"
        )
        result = detect_det002(event)
        self.assertNotIn("not-for-output", json.dumps(result))
        self.assertNotIn("1%27", json.dumps(result))

    def test_invalid_schema_version_fails(self):
        event = sample_event()
        event["schema_version"] = "999"
        with self.assertRaises(ValueError):
            detect_det002(event)

    def test_naive_detected_at_fails(self):
        with self.assertRaises(ValueError):
            detect_det002(sample_event(), detected_at=datetime(2026, 11, 4))

    def test_synthetic_result_satisfies_detection_json_schema(self):
        try:
            from jsonschema import Draft202012Validator
        except ImportError:
            self.skipTest("Install detection-correlation/requirements-dev.txt")
        schema = json.loads(
            (ROOT / "docs/specs/schemas/detection-result.schema.json")
            .read_text(encoding="utf-8")
        )
        Draft202012Validator(schema).validate(
            detect_det002(sample_event(), detected_at=UTC_TEST_TIME)
        )

    def test_cli_emits_one_detection_and_no_sensitive_query(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "events.jsonl"
            normal = sample_event()
            normal["http"]["url_path"] = "/"
            suspicious = sample_event()
            suspicious["http"]["url_path"] += "&token=secret-canary"
            source.write_text(
                "\n".join(json.dumps(record) for record in [normal, suspicious]) + "\n",
                encoding="utf-8",
            )
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main(["--input", str(source)])
            self.assertEqual(code, 0)
            lines = output.getvalue().splitlines()
            self.assertEqual(len(lines), 1)
            self.assertNotIn("secret-canary", lines[0])

    def test_cli_bad_json_reports_error_without_raw_content(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "events.jsonl"
            source.write_text('{"token":"very-secret"\n', encoding="utf-8")
            error = io.StringIO()
            with contextlib.redirect_stderr(error):
                code = main(["--input", str(source)])
            self.assertEqual(code, 1)
            self.assertIn("invalid JSON", error.getvalue())
            self.assertNotIn("very-secret", error.getvalue())

    def test_baseline_001_real_logs_have_zero_matches(self):
        # This test uses the repository's real sanitized BASE-001 files,
        # not a fabricated approximation of their HTTP requests.
        nginx_path = ROOT / "lab/samples/nginx/baseline-001.log"
        suricata_path = ROOT / "lab/samples/suricata/baseline-001.jsonl"
        if not nginx_path.is_file() or not suricata_path.is_file():
            self.skipTest("Requires checked-in BASE-001 Nginx/Suricata sample files")
        from app.ingestion.pipeline import ingest_nginx_file, ingest_suricata_file

        nginx = ingest_nginx_file(
            ROOT / "lab/samples/nginx/baseline-001.log",
            source_id="baseline-001-nginx",
        )
        suricata = ingest_suricata_file(
            ROOT / "lab/samples/suricata/baseline-001.jsonl",
            source_id="baseline-001-suricata",
        )
        self.assertEqual((len(nginx.events), len(suricata.events)), (9, 9))
        self.assertEqual(len(nginx.errors) + len(suricata.errors), 0)
        self.assertEqual(detect_events(nginx.events + suricata.events), [])


if __name__ == "__main__":
    unittest.main()
