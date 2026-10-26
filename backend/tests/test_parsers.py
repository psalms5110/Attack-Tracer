import json
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.parsers.nginx import LogParseError, parse_nginx_line
from app.parsers.suricata import (
    SuricataParseError,
    parse_suricata_line,
)


NGINX_SAMPLE = (
    PROJECT_ROOT / "lab" / "samples" / "nginx" / "baseline-001.log"
)

SURICATA_SAMPLE = (
    PROJECT_ROOT / "lab" / "samples" / "suricata" / "baseline-001.jsonl"
)


class TestNginxParser(unittest.TestCase):

    def test_parse_valid_line(self):
        line = (
            '192.0.2.10 - - [14/Oct/2026:12:48:02 +0000] '
            '"GET / HTTP/1.1" 200 2444 '
            '"http://192.0.2.20/security.php" '
            '"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"'
        )

        result = parse_nginx_line(line)

        self.assertEqual(result["remote_addr"], "192.0.2.10")
        self.assertEqual(result["request_method"], "GET")
        self.assertEqual(result["request_uri"], "/")
        self.assertEqual(result["status_code"], 200)
        self.assertEqual(result["body_bytes_sent"], 2444)
        self.assertEqual(result["raw_line"], line)

    def test_empty_line_raises_error(self):
        with self.assertRaises(LogParseError):
            parse_nginx_line("")

    def test_invalid_line_raises_error(self):
        with self.assertRaises(LogParseError):
            parse_nginx_line("this is not a valid nginx access log")

    def test_baseline_sample(self):
        self.assertTrue(
            NGINX_SAMPLE.is_file(),
            f"Nginx 샘플 파일을 찾을 수 없습니다: {NGINX_SAMPLE}",
        )

        lines = [
            line
            for line in NGINX_SAMPLE.read_text(
                encoding="utf-8"
            ).splitlines()
            if line.strip()
        ]

        self.assertGreater(len(lines), 0)

        parsed = [parse_nginx_line(line) for line in lines]

        self.assertEqual(len(parsed), len(lines))

        for event in parsed:
            self.assertIsInstance(event["status_code"], int)
            self.assertIsInstance(event["raw_line"], str)


class TestSuricataParser(unittest.TestCase):

    def test_parse_valid_json_line(self):
        record = {
            "timestamp": "2026-10-14T12:48:02.000000+0000",
            "event_type": "http",
            "src_ip": "192.0.2.10",
            "src_port": 12345,
            "dest_ip": "192.0.2.20",
            "dest_port": 80,
            "proto": "TCP",
            "http": {
                "hostname": "192.0.2.20",
                "url": "/",
                "http_method": "GET",
                "status": 200,
            },
        }

        line = json.dumps(record)
        result = parse_suricata_line(line)

        self.assertEqual(result["timestamp"], record["timestamp"])
        self.assertEqual(result["event_type"], "http")
        self.assertEqual(result["src_ip"], "192.0.2.10")
        self.assertEqual(result["dest_ip"], "192.0.2.20")
        self.assertEqual(result["http"]["http_method"], "GET")
        self.assertEqual(result["raw_event"], record)
        self.assertEqual(result["raw_line"], line)

    def test_empty_line_raises_error(self):
        with self.assertRaises(SuricataParseError):
            parse_suricata_line("")

    def test_invalid_json_raises_error(self):
        with self.assertRaises(SuricataParseError):
            parse_suricata_line('{"timestamp":')

    def test_json_array_raises_error(self):
        with self.assertRaises(SuricataParseError):
            parse_suricata_line("[]")

    def test_missing_timestamp_raises_error(self):
        with self.assertRaises(SuricataParseError):
            parse_suricata_line(
                json.dumps({"event_type": "http"})
            )

    def test_missing_event_type_raises_error(self):
        with self.assertRaises(SuricataParseError):
            parse_suricata_line(
                json.dumps({"timestamp": "2026-10-14T12:48:02Z"})
            )

    def test_baseline_sample(self):
        self.assertTrue(
            SURICATA_SAMPLE.is_file(),
            f"Suricata 샘플 파일을 찾을 수 없습니다: {SURICATA_SAMPLE}",
        )

        lines = [
            line
            for line in SURICATA_SAMPLE.read_text(
                encoding="utf-8"
            ).splitlines()
            if line.strip()
        ]

        self.assertGreater(len(lines), 0)

        parsed = [parse_suricata_line(line) for line in lines]

        self.assertEqual(len(parsed), len(lines))

        for event in parsed:
            self.assertIsInstance(event["timestamp"], str)
            self.assertIsInstance(event["event_type"], str)
            self.assertIsInstance(event["raw_event"], dict)


if __name__ == "__main__":
    unittest.main()
