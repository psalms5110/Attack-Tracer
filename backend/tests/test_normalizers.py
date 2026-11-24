
import json
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"
SCHEMA_PATH = (
    PROJECT_ROOT
    / "docs"
    / "specs"
    / "schemas"
    / "common-event.schema.json"
)

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from jsonschema import Draft202012Validator

from app.normalizers.common_event import (
    NormalizationError,
    normalize_nginx,
    normalize_suricata,
)

with SCHEMA_PATH.open("r", encoding="utf-8") as file:
    COMMON_EVENT_SCHEMA = json.load(file)

Draft202012Validator.check_schema(COMMON_EVENT_SCHEMA)
COMMON_EVENT_VALIDATOR = Draft202012Validator(COMMON_EVENT_SCHEMA)


def assert_common_event_valid(test_case, event):
    errors = sorted(
        COMMON_EVENT_VALIDATOR.iter_errors(event),
        key=lambda error: list(error.absolute_path),
    )

    messages = "\n".join(
        f"- {list(error.absolute_path)}: {error.message}"
        for error in errors
    )

    test_case.assertEqual(
        errors,
        [],
        f"Common Event 스키마 검증 실패:\n{messages}",
    )


class TestNginxNormalizer(unittest.TestCase):

    def test_normalize_nginx_event(self):
        parsed = {
            "timestamp": "14/Oct/2026:12:48:02 +0000",
            "remote_addr": "192.0.2.10",
            "remote_user": None,
            "request_method": "GET",
            "request_uri": "/?page=1",
            "request_protocol": "HTTP/1.1",
            "status_code": 200,
            "body_bytes_sent": 2444,
            "http_referer": None,
            "http_user_agent": "test-agent",
            "raw_line": "original nginx line",
        }

        event = normalize_nginx(
            parsed,
            event_id="test-nginx-001",
            source_id="baseline-001-nginx",
            record_locator="line:1",
        )

        assert_common_event_valid(self, event)

        self.assertEqual(event["schema_version"], "0.1.0")
        self.assertEqual(event["source_type"], "nginx")
        self.assertEqual(event["timestamp"], "2026-10-14T12:48:02Z")
        self.assertEqual(event["event_action"], "http_request")
        self.assertEqual(event["src_ip"], "192.0.2.10")
        self.assertIsNone(event["dst_ip"])
        self.assertEqual(event["http"]["url_path"], "/?page=1")
        self.assertEqual(event["http"]["status_code"], 200)
        self.assertEqual(event["raw_event"], "original nginx line")
        self.assertEqual(
            event["raw_ref"],
            {
                "source_id": "baseline-001-nginx",
                "record_locator": "line:1",
            },
        )

    def test_nginx_sensitive_query_is_redacted(self):
        parsed = {
            "timestamp": "14/Oct/2026:12:48:02 +0000",
            "request_method": "GET",
            "request_uri": "/login?token=abc123&page=1",
            "status_code": 200,
            "raw_line": 'GET /login?token=abc123&page=1 HTTP/1.1',
        }

        event = normalize_nginx(
            parsed,
            event_id="test-nginx-secret",
            source_id="s1",
            record_locator="line:1",
        )

        self.assertEqual(
            event["http"]["url_path"],
            "/login?token=%5BREDACTED%5D&page=1",
        )
        self.assertNotIn("abc123", event["raw_event"])
        self.assertIn("page=1", event["raw_event"])

    def test_invalid_timestamp_raises_error(self):
        with self.assertRaises(NormalizationError):
            normalize_nginx(
                {"timestamp": "not-a-timestamp"},
                event_id="e1",
                source_id="s1",
                record_locator="line:1",
            )

    def test_missing_identifier_raises_error(self):
        parsed = {
            "timestamp": "14/Oct/2026:12:48:02 +0000",
        }

        with self.assertRaises(NormalizationError):
            normalize_nginx(
                parsed,
                event_id="",
                source_id="s1",
                record_locator="line:1",
            )

    def test_fractional_http_status_raises_error(self):
        parsed = {
            "timestamp": "14/Oct/2026:12:48:02 +0000",
            "request_method": "GET",
            "request_uri": "/",
            "status_code": 200.5,
        }

        with self.assertRaises(NormalizationError):
            normalize_nginx(
                parsed,
                event_id="e1",
                source_id="s1",
                record_locator="line:1",
            )


class TestSuricataNormalizer(unittest.TestCase):

    def test_normalize_http_event(self):
        parsed = {
            "timestamp": "2026-10-14T12:48:02.000000+0000",
            "event_type": "http",
            "src_ip": "192.0.2.10",
            "src_port": 12345,
            "dest_ip": "192.0.2.20",
            "dest_port": 80,
            "proto": "TCP",
            "http": {
                "http_method": "GET",
                "url": "/index.php?id=1",
                "status": 200,
            },
            "raw_event": {
                "event_type": "http",
                "src_ip": "192.0.2.10",
            },
        }

        event = normalize_suricata(
            parsed,
            event_id="test-suricata-001",
            source_id="baseline-001-suricata",
            record_locator="line:1",
        )

        assert_common_event_valid(self, event)

        self.assertEqual(event["source_type"], "suricata")
        self.assertEqual(event["event_category"], "web")
        self.assertEqual(event["event_action"], "http_request")
        self.assertEqual(event["timestamp"], "2026-10-14T12:48:02Z")
        self.assertEqual(event["src_port"], 12345)
        self.assertEqual(event["dst_ip"], "192.0.2.20")
        self.assertEqual(event["dst_port"], 80)
        self.assertEqual(event["http"]["url_path"], "/index.php?id=1")
        self.assertEqual(event["http"]["status_code"], 200)

    def test_suricata_nested_sensitive_data_is_redacted(self):
        parsed = {
            "timestamp": "2026-10-14T12:48:02Z",
            "event_type": "http",
            "http": {
                "http_method": "GET",
                "url": "/login?token=abc123&page=1",
            },
            "raw_event": {
                "event_type": "http",
                "http": {
                    "password": "my-secret",
                    "url": "/login?token=abc123&page=1",
                },
            },
        }

        event = normalize_suricata(
            parsed,
            event_id="test-suricata-secret",
            source_id="s1",
            record_locator="line:1",
        )

        self.assertEqual(
            event["raw_event"]["http"]["password"],
            "[REDACTED]",
        )
        self.assertNotIn(
            "abc123",
            json.dumps(event["raw_event"]),
        )
        self.assertEqual(
            event["http"]["url_path"],
            "/login?token=%5BREDACTED%5D&page=1",
        )

        self.assertEqual(
            event["source_fields"]["http"]["url"],
            "/login?token=[REDACTED]&page=1",
        )
        self.assertNotIn(
            "abc123",
            json.dumps(event["source_fields"]),
        )
        self.assertIn(
            "page=1",
            event["source_fields"]["http"]["url"],
        )

    def test_normalize_flow_event(self):
        parsed = {
            "timestamp": "2026-10-14T12:48:02+0000",
            "event_type": "flow",
            "src_ip": "192.0.2.10",
            "src_port": 12345,
            "dest_ip": "192.0.2.20",
            "dest_port": 80,
            "raw_event": {"event_type": "flow"},
        }

        event = normalize_suricata(
            parsed,
            event_id="test-flow-001",
            source_id="baseline-001-suricata",
            record_locator="line:2",
        )

        assert_common_event_valid(self, event)

        self.assertEqual(event["event_category"], "network")
        self.assertEqual(event["event_action"], "flow")
        self.assertIsNone(event["http"])

    def test_suricata_flow_id_is_preserved_separately_from_event_id(self):
        flow_id = 2130549218511174

        parsed = {
            "timestamp": "2026-10-14T12:48:02Z",
            "event_type": "http",
            "flow_id": flow_id,
            "http": {
                "http_method": "GET",
                "url": "/index.php?id=1",
            },
        }

        event = normalize_suricata(
            parsed,
            event_id="http-event-001",
            source_id="s1",
            record_locator="line:1",
        )

        assert_common_event_valid(self, event)

        self.assertEqual(event["event_id"], "http-event-001")
        self.assertEqual(event["source_fields"]["flow_id"], flow_id)
        self.assertNotEqual(event["event_id"], str(flow_id))

    def test_suricata_http_events_can_share_flow_id(self):
        shared_flow_id = 2130549218511174

        def normalize_http(event_id, locator, url):
            return normalize_suricata(
                {
                    "timestamp": "2026-10-14T12:48:02Z",
                    "event_type": "http",
                    "flow_id": shared_flow_id,
                    "http": {
                        "http_method": "GET",
                        "url": url,
                    },
                },
                event_id=event_id,
                source_id="s1",
                record_locator=locator,
            )

        first = normalize_http(
            "http-event-001",
            "line:1",
            "/index.php?id=1",
        )
        second = normalize_http(
            "http-event-002",
            "line:2",
            "/index.php?id=2",
        )

        assert_common_event_valid(self, first)
        assert_common_event_valid(self, second)

        self.assertNotEqual(first["event_id"], second["event_id"])
        self.assertEqual(
            first["source_fields"]["flow_id"],
            second["source_fields"]["flow_id"],
        )

    def test_suricata_missing_fields_are_null(self):
        event = normalize_suricata(
            {
                "timestamp": "2026-10-14T12:48:02Z",
                "event_type": "http",
                "http": {
                    "http_method": "GET",
                    "url": "/",
                },
            },
            event_id="http-event-null",
            source_id="s1",
            record_locator="line:1",
        )

        assert_common_event_valid(self, event)

        self.assertIsNone(event["host"])
        self.assertIsNone(event["user"])
        self.assertIsNone(event["process"])
        self.assertIsNone(event["src_ip"])
        self.assertIsNone(event["src_port"])
        self.assertIsNone(event["dst_ip"])
        self.assertIsNone(event["dst_port"])
        self.assertIsNone(event["http"]["status_code"])

    def test_invalid_port_raises_error(self):
        parsed = {
            "timestamp": "2026-10-14T12:48:02Z",
            "event_type": "flow",
            "src_port": 70000,
        }

        with self.assertRaises(NormalizationError):
            normalize_suricata(
                parsed,
                event_id="e1",
                source_id="s1",
                record_locator="line:1",
            )

    def test_fractional_port_raises_error(self):
        parsed = {
            "timestamp": "2026-10-14T12:48:02Z",
            "event_type": "flow",
            "src_port": 80.9,
        }

        with self.assertRaises(NormalizationError):
            normalize_suricata(
                parsed,
                event_id="e1",
                source_id="s1",
                record_locator="line:1",
            )


if __name__ == "__main__":
    unittest.main()
