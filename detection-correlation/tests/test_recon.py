"""Unit tests for DET-001 on synthetic normalized Suricata flow records."""
from __future__ import annotations

import contextlib
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "detection-correlation"))
sys.path.insert(0, str(ROOT / "backend"))

from detection_engine.recon import detect_det001, main

BASE = datetime(2026, 10, 24, 17, 29, 48, tzinfo=timezone.utc)
DETECTED_AT = datetime(2026, 10, 25, tzinfo=timezone.utc)


def flow(port, offset, index, *, src="192.0.2.10", dst="192.0.2.20",
         source_id="RECON-001-suricata", proto="TCP", flow_id=None):
    return {
        "schema_version": "0.1.0",
        "event_id": f"evt_flow_{index}",
        "timestamp": (BASE + timedelta(seconds=offset)).isoformat().replace("+00:00", "Z"),
        "source_type": "suricata",
        "event_category": "network",
        "event_action": "flow",
        "host": None, "user": None, "process": None,
        "src_ip": src, "src_port": 41000 + index,
        "dst_ip": dst, "dst_port": port,
        "http": None,
        "source_fields": {"proto": proto, "flow_id": index + 1000 if flow_id is None else flow_id},
        "raw_ref": {"source_id": source_id, "record_locator": f"synthetic#L{index}"},
        "raw_event": None,
    }


class Det001ReconTests(unittest.TestCase):
    def setUp(self):
        self.ports = [22, 80, 443, 8000]
        self.flows = [flow(port, i, i + 1) for i, port in enumerate(self.ports)]

    def detect(self, records=None, **kwargs):
        return detect_det001(
            self.flows if records is None else records,
            detected_at=DETECTED_AT,
            **kwargs,
        )

    def test_four_distinct_ports_yield_one_unconfirmed_detection(self):
        result = self.detect()
        self.assertEqual(len(result), 1)
        detection = result[0]
        self.assertEqual(detection["rule_id"], "DET-001")
        self.assertEqual(detection["detection_type"], "network_recon")
        self.assertEqual(detection["assessment"], "suspicious_activity")
        self.assertEqual(detection["severity"], "low")
        self.assertIsNone(detection["confidence"])
        self.assertEqual(detection["matched_fields"]["unique_dst_port_count"], 4)
        self.assertEqual(detection["event_ids"], [e["event_id"] for e in self.flows])
        self.assertEqual(detection["detected_at"], "2026-10-25T00:00:00.000000Z")

    def test_three_ports_not_enough(self):
        self.assertEqual(self.detect(self.flows[:3]), [])

    def test_repeat_one_port_does_not_raise_port_count(self):
        records = [flow(80, i, i + 1) for i in range(10)]
        self.assertEqual(self.detect(records), [])

    def test_duplicate_flow_id_cannot_inflate_port_count(self):
        records = [flow(p, i, i + 1, flow_id=1000) for i, p in enumerate(self.ports)]
        self.assertEqual(self.detect(records), [])

    def test_different_source_destination_and_collection_partition(self):
        records = [
            flow(22, 0, 1, src="192.0.2.10"),
            flow(80, 1, 2, src="192.0.2.10"),
            flow(443, 2, 3, src="192.0.2.11"),
            flow(8000, 3, 4, src="192.0.2.11"),
        ]
        self.assertEqual(self.detect(records), [])
        records = [
            flow(p, i, i + 1, dst="192.0.2.20" if i < 2 else "192.0.2.21")
            for i, p in enumerate(self.ports)
        ]
        self.assertEqual(self.detect(records), [])
        records = [
            flow(p, i, i + 1, source_id="RECON-A" if i < 2 else "RECON-B")
            for i, p in enumerate(self.ports)
        ]
        self.assertEqual(self.detect(records), [])

    def test_window_boundary_and_outside_window(self):
        records = [flow(22, 0, 1), flow(80, 20, 2), flow(443, 40, 3), flow(8000, 60, 4)]
        self.assertEqual(len(self.detect(records)), 1)
        records[-1]["timestamp"] = (BASE + timedelta(seconds=60, microseconds=1)).isoformat().replace("+00:00", "Z")
        self.assertEqual(self.detect(records), [])

    def test_https_web_records_and_unverified_flow_inputs_ignored(self):
        http = flow(80, 0, 8)
        http["event_action"] = "http_request"
        http["event_category"] = "web"
        http["http"] = {"method": "GET", "url_path": "/", "status_code": 200}
        self.assertEqual(self.detect(self.flows[:3] + [http]), [])
        udp = flow(8000, 3, 4, proto="UDP")
        self.assertEqual(self.detect(self.flows[:3] + [udp]), [])
        missing = flow(8000, 3, 4)
        missing["source_fields"].pop("flow_id")
        self.assertEqual(self.detect(self.flows[:3] + [missing]), [])

    def test_untraceable_flow_cannot_supply_fourth_port(self):
        for locator in (None, "", " \t ", 42):
            with self.subTest(locator=locator):
                records = [dict(item, raw_ref=dict(item["raw_ref"])) for item in self.flows]
                records[-1]["raw_ref"]["record_locator"] = locator
                self.assertEqual(self.detect(records), [])
        records = [dict(item, raw_ref=dict(item["raw_ref"])) for item in self.flows]
        del records[-1]["raw_ref"]["record_locator"]
        self.assertEqual(self.detect(records), [])
        # An independently traceable observation can still complete the window.
        replacement = flow(8000, 4, 9)
        findings = self.detect(records + [replacement])
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["event_ids"],
                         [e["event_id"] for e in self.flows[:3]] + [replacement["event_id"]])

    def test_no_ip_or_port_no_match(self):
        for attr, bad_value in (("src_ip", None), ("dst_ip", "invalid"), ("dst_port", None), ("dst_port", True)):
            with self.subTest(attr=attr):
                records = [dict(item) for item in self.flows]
                records[-1][attr] = bad_value
                self.assertEqual(self.detect(records), [])

    def test_duplicate_event_id_is_error(self):
        with self.assertRaisesRegex(ValueError, "duplicate event_id"):
            self.detect(self.flows + [self.flows[0]])

    def test_bad_timestamp_fails_closed(self):
        records = [dict(item) for item in self.flows]
        records[-1]["timestamp"] = "2026-10-24T17:29:51+09:00"
        with self.assertRaisesRegex(ValueError, "UTC"):
            self.detect(records)

    def test_deterministic_id_and_order_on_shuffled_input(self):
        first = self.detect()[0]
        second = self.detect(list(reversed(self.flows)))[0]
        self.assertEqual(first, second)

    def test_nonoverlapping_bursts_produce_distinct_results(self):
        records = self.flows + [flow(p, 200+i, 10+i) for i, p in enumerate(self.ports)]
        result = self.detect(records)
        self.assertEqual(len(result), 2)
        self.assertEqual(len({r["detection_id"] for r in result}), 2)

    def test_no_secret_or_network_identity_in_output(self):
        result = json.dumps(self.detect(), ensure_ascii=False)
        self.assertNotIn("192.0.2.10", result)
        self.assertNotIn("192.0.2.20", result)
        self.assertNotIn("8000", result)
        self.assertNotIn("/var/log/", result)

    def test_config_boundaries(self):
        for kwargs in (
            {"min_ports": True}, {"min_ports": 1}, {"min_ports": 101},
            {"window_seconds": 0}, {"window_seconds": float("nan")},
            {"window_seconds": float("inf")}, {"window_seconds": True},
        ):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    self.detect(**kwargs)
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            detect_det001(self.flows, detected_at=datetime(2026, 10, 25))

    def test_backend_contract_schema_when_available(self):
        record = self.detect()[0]
        try:
            from jsonschema import Draft202012Validator
        except ImportError:
            self.skipTest("jsonschema not available")
        path = ROOT / "docs/specs/schemas/detection-result.schema.json"
        if not path.is_file():
            self.skipTest("full repository schema not available")
        schema = json.loads(path.read_text(encoding="utf-8"))
        Draft202012Validator(schema).validate(record)
        try:
            from app.repositories.result_repository import PostgresDetectionRepository
        except ImportError:
            self.skipTest("Backend dependencies not installed")
        self.assertEqual(
            PostgresDetectionRepository._validate_detection(record),
            record["event_ids"],
        )

    def test_cli_produces_one_jsonl_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "flows.jsonl"
            path.write_text(
                "\n".join(json.dumps(e) for e in self.flows) + "\n",
                encoding="utf-8",
            )
            capture = io.StringIO()
            with contextlib.redirect_stdout(capture):
                self.assertEqual(main(["--input", str(path)]), 0)
            rows = capture.getvalue().splitlines()
            self.assertEqual(len(rows), 1)
            self.assertEqual(json.loads(rows[0])["rule_id"], "DET-001")


if __name__ == "__main__":
    unittest.main()
