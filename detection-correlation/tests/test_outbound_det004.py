"""DET-004 synthetic tests, including the existing parser/normalizer path."""
import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import unittest

from app.parsers.suricata import parse_suricata_line
from app.normalizers.common_event import normalize_suricata
from detection_engine.outbound import ReviewedOutboundEndpoint, detect_det004

NOW = datetime(2026, 11, 24, tzinfo=timezone.utc)


def event():
    parsed = parse_suricata_line(json.dumps({
        "timestamp": "2026-11-24T00:00:00Z", "event_type": "flow",
        "src_ip": "192.0.2.10", "dest_ip": "198.51.100.20",
        "src_port": 41234, "dest_port": 443, "proto": "TCP",
        "flow_id": 987654321, "flow": {"bytes_toserver": 42},
    }))
    return normalize_suricata(
        parsed, event_id="synthetic_outbound_01",
        source_id="synthetic-private-partition", record_locator="PRIVATE-LOCATOR",
    )


class OutboundDetectionTests(unittest.TestCase):
    def setUp(self):
        self.endpoint = ReviewedOutboundEndpoint(
            "synthetic-private-partition", "192.0.2.10", "198.51.100.20", "TCP", 443,
        )

    def run_rule(self, value, endpoint=None):
        return detect_det004(value, endpoint=endpoint or self.endpoint, detected_at=NOW)

    def test_parser_normalizer_positive_and_schemas(self):
        value = event()
        result = self.run_rule(value)
        self.assertEqual(result["rule_id"], "DET-004")
        self.assertEqual(result["event_ids"], ["synthetic_outbound_01"])
        self.assertEqual(result["assessment"], "suspicious_activity")
        self.assertEqual(result["severity"], "low")
        self.assertIsNone(result["confidence"])
        from jsonschema import Draft202012Validator
        root = Path(__file__).resolve().parents[2]
        for name, record in (("common-event", value), ("detection-result", result)):
            schema = json.loads((root / "docs/specs/schemas" / (name + ".schema.json")).read_text())
            Draft202012Validator(schema).validate(record)

    def test_reverse_and_other_endpoints_not_matched(self):
        for changes in (
            {"src_ip": "198.51.100.20", "dst_ip": "192.0.2.10"},
            {"src_ip": "192.0.2.11"}, {"dst_ip": "198.51.100.21"},
            {"dst_port": 80}, {"dst_port": True}, {"dst_port": None},
            {"src_port": None}, {"src_port": 0},
        ):
            with self.subTest(changes=changes):
                self.assertIsNone(self.run_rule(dict(event(), **changes)))

    def test_wrong_source_category_action(self):
        for changes in ({"source_type": "nginx"}, {"event_category": "web"},
                        {"event_action": "http_request"}, {"event_action": "suricata_alert"}):
            self.assertIsNone(self.run_rule(dict(event(), **changes)))

    def test_missing_or_unreviewed_collection(self):
        for ref in (None, {}, {"source_id": "other", "record_locator": "line"},
                    {"source_id": self.endpoint.source_id, "record_locator": ""}):
            self.assertIsNone(self.run_rule(dict(event(), raw_ref=ref)))

    def test_missing_or_invalid_flow_identity(self):
        for flow_id in (None, False, True, 0, -1, 2.5, "", "abc", "000", " 1", []):
            value = event()
            value["source_fields"]["flow_id"] = flow_id
            self.assertIsNone(self.run_rule(value))
        value = event()
        value["source_fields"]["flow_id"] = "123"
        self.assertIsNotNone(self.run_rule(value))

    def test_uint64_flow_identity_boundary(self):
        maximum = 2**64 - 1
        for fid in (1, maximum, "1", str(maximum), "0001", "000" + str(maximum)):
            with self.subTest(fid=fid):
                value = event()
                value["source_fields"]["flow_id"] = fid
                before = copy.deepcopy(value)
                self.assertIsNotNone(self.run_rule(value))
                self.assertEqual(value, before)
        for fid in (maximum + 1, str(maximum + 1), "000" + str(maximum + 1),
                    "9" * 5000, "１２３", "+1", "1\n", "0000"):
            with self.subTest(kind=type(fid).__name__, length=len(str(fid))):
                value = event()
                value["source_fields"]["flow_id"] = fid
                self.assertIsNone(self.run_rule(value))

    def test_invalid_identity_text_and_evidence_references(self):
        for bad in ("a\x00b", "a\ud800b", "a\udcffb"):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises(ValueError):
                    ReviewedOutboundEndpoint(bad, "192.0.2.10", "198.51.100.20", "TCP", 443)
                value = event()
                value["raw_ref"]["record_locator"] = bad
                self.assertIsNone(self.run_rule(value))
                with self.assertRaisesRegex(ValueError, "valid event_id"):
                    self.run_rule(dict(event(), event_id=bad))

    def test_unicode_references_and_port_boundaries(self):
        for port in (1, 65535):
            with self.subTest(port=port):
                endpoint = ReviewedOutboundEndpoint("합성 구획", "192.0.2.10",
                                                    "198.51.100.20", "TCP", port)
                value = dict(event(), event_id="합성 이벤트", src_port=port, dst_port=port)
                value["raw_ref"] = {"source_id": endpoint.source_id,
                                    "record_locator": "합성 기록"}
                finding = self.run_rule(value, endpoint)
                self.assertEqual(finding["event_ids"], ["합성 이벤트"])
                self.assertEqual(finding, self.run_rule(value, endpoint))
        for port in (-1, 0, 65536, 443.0, True):
            with self.subTest(port=port):
                self.assertIsNone(self.run_rule(dict(event(), src_port=port)))
                with self.assertRaises(ValueError):
                    ReviewedOutboundEndpoint("partition", "192.0.2.10",
                                             "198.51.100.20", "TCP", port)

    def test_protocol_must_match(self):
        for protocol in ("UDP", "tcp", None, [], "ICMP"):
            value = event()
            value["source_fields"]["proto"] = protocol
            self.assertIsNone(self.run_rule(value))
        value = event()
        value["source_fields"]["proto"] = "UDP"
        endpoint = ReviewedOutboundEndpoint(self.endpoint.source_id,
                                            self.endpoint.internal_ip,
                                            self.endpoint.external_ip, "UDP", 443)
        self.assertIsNotNone(self.run_rule(value, endpoint))

    def test_ipv6_canonical_and_no_implicit_public_ip_policy(self):
        endpoint = ReviewedOutboundEndpoint("synthetic-private-partition",
                                            "2001:db8::10", "2001:db8::20", "TCP", 443)
        value = dict(event(), src_ip="2001:0db8:0:0:0:0:0:10", dst_ip="2001:db8::20")
        self.assertIsNotNone(self.run_rule(value, endpoint))
        self.assertIsNone(self.run_rule(dict(value, src_ip="::ffff:192.0.2.10"), endpoint))

    def test_reject_invalid_review_policy(self):
        for source, dst, port in (
            ("192.0.2.10", "192.0.2.10", 443), ("192.0.2.10", "bad", 443),
            ("192.0.2.10", "224.0.0.1", 443), ("192.0.2.10", "127.0.0.1", 443),
            ("192.0.2.10", "2001:db8::20", 443), ("0.0.0.0", "198.51.100.20", 443),
            ("192.0.2.10", "198.51.100.20", True), ("192.0.2.10", "198.51.100.20", 0),
        ):
            with self.assertRaises(ValueError):
                ReviewedOutboundEndpoint("partition", source, dst, "TCP", port)
        with self.assertRaises(ValueError):
            ReviewedOutboundEndpoint("", "192.0.2.10", "198.51.100.20", "TCP", 443)
        with self.assertRaises(ValueError):
            ReviewedOutboundEndpoint("partition", "192.0.2.10", "198.51.100.20", "ICMP", 443)
        with self.assertRaises(TypeError):
            detect_det004(event())
        with self.assertRaises(TypeError):
            detect_det004(event(), endpoint=None)

    def test_no_raw_fields_determinism_and_no_mutation(self):
        value = event()
        value["raw_event"] = {"marker": "PRIVATE-RAW"}
        before = copy.deepcopy(value)
        result = self.run_rule(value)
        self.assertEqual(result, self.run_rule(value))
        self.assertEqual(value, before)
        self.assertNotEqual(result["detection_id"],
                            self.run_rule(dict(value, event_id="other"))["detection_id"])
        text = json.dumps(dict(result, detection_id=""))
        for secret in ("192.0.2.10", "198.51.100.20", "41234", "987654321",
                       "PRIVATE-", "synthetic-private", "raw_ref", "bytes_toserver"):
            self.assertNotIn(secret, text)

    def test_invalid_matching_event_identity_or_time(self):
        for key, value in (("event_id", ""), ("timestamp", "not-a-time"),
                           ("timestamp", "2026-11-24T00:00:00"), ("schema_version", "2.0")):
            with self.assertRaises(ValueError):
                self.run_rule(dict(event(), **{key: value}))


if __name__ == "__main__":
    unittest.main()
