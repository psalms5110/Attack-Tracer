"""Synthetic DET-003 contract tests; not actual auditd evidence."""
import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import unittest

from detection_engine.host import ServiceIdentity, detect_det003

NOW = datetime(2026, 11, 24, tzinfo=timezone.utc)


def event():
    return {
        "schema_version": "0.1.0", "event_id": "synthetic_host_01",
        "timestamp": "2026-11-24T00:00:00Z",
        "source_type": "auditd", "event_category": "host",
        "event_action": "process_exec", "host": "synthetic-private-host",
        "user": "synthetic-private-user", "process": "/usr/bin/dash",
        "src_ip": None, "dst_ip": None, "src_port": None, "dst_port": None,
        "http": None,
        "source_fields": {"syscall": "execve", "success": True, "euid": 1234,
                          "auid": 7777, "argv": ["PRIVATE-ARG"]},
        "raw_ref": {"source_id": "synthetic-private-partition",
                    "record_locator": "PRIVATE-LOCATOR"},
        "raw_event": "PRIVATE-RAW",
    }


class HostDetectionTests(unittest.TestCase):
    def setUp(self):
        self.identity = ServiceIdentity("synthetic-private-partition",
                                        "synthetic-private-host", 1234)

    def run_rule(self, value):
        return detect_det003(value, identity=self.identity, detected_at=NOW)

    def test_positive_and_schema(self):
        result = self.run_rule(event())
        self.assertEqual(result["rule_id"], "DET-003")
        self.assertEqual(result["event_ids"], ["synthetic_host_01"])
        self.assertEqual(result["assessment"], "suspicious_activity")
        self.assertEqual(result["severity"], "low")
        self.assertIsNone(result["confidence"])
        from jsonschema import Draft202012Validator
        root = Path(__file__).resolve().parents[2]
        for name, record in (("common-event", event()), ("detection-result", result)):
            schema = json.loads((root / "docs/specs/schemas" / (name + ".schema.json")).read_text())
            Draft202012Validator(schema).validate(record)

    def test_execveat(self):
        value = event()
        value["source_fields"]["syscall"] = "execveat"
        self.assertIsNotNone(self.run_rule(value))

    def test_normal_program_or_unverified_path(self):
        for process in ("/usr/bin/whoami", "/usr/bin/cat", "bash",
                        "/tmp/bash", "/bin/bash -c", None, []):
            with self.subTest(process=process):
                self.assertIsNone(self.run_rule(dict(event(), process=process)))

    def test_wrong_source_category_action_host(self):
        for key, value in (("source_type", "suricata"), ("event_category", "web"),
                           ("event_action", "process_execution"), ("host", None),
                           ("host", "other-host")):
            with self.subTest(key=key, value=value):
                self.assertIsNone(self.run_rule(dict(event(), **{key: value})))

    def test_missing_or_wrong_partition_and_locator(self):
        for ref in (None, {}, {"source_id": "other", "record_locator": "line"},
                    {"source_id": self.identity.source_id, "record_locator": ""}):
            self.assertIsNone(self.run_rule(dict(event(), raw_ref=ref)))

    def test_failed_or_ambiguous_exec(self):
        for success in (False, None, "yes", 1):
            value = event()
            value["source_fields"]["success"] = success
            self.assertIsNone(self.run_rule(value))
        for syscall in (59, "59", "connect", None, []):
            value = event()
            value["source_fields"]["syscall"] = syscall
            self.assertIsNone(self.run_rule(value))

    def test_euid_not_auid_or_username(self):
        for uid in (None, True, "1234", 1234.0, 0, 4294967295, 999):
            value = event()
            value["source_fields"].update(euid=uid, auid=1234)
            self.assertIsNone(self.run_rule(value))
        value = event()
        del value["source_fields"]["euid"]
        self.assertIsNone(self.run_rule(value))

    def test_no_default_identity_and_invalid_config(self):
        for uid in (None, 0, True, "1234", -1, 4294967295):
            with self.assertRaises(ValueError):
                ServiceIdentity("partition", "host", uid)
        with self.assertRaises(TypeError):
            detect_det003(event())
        with self.assertRaises(TypeError):
            detect_det003(event(), identity=None)

    def test_determinism_no_mutation_and_no_raw_data(self):
        value = event()
        before = copy.deepcopy(value)
        result = self.run_rule(value)
        self.assertEqual(result, self.run_rule(value))
        self.assertEqual(value, before)
        other = self.run_rule(dict(value, event_id="other"))
        self.assertNotEqual(result["detection_id"], other["detection_id"])
        text = json.dumps(result)
        for marker in ("synthetic-private", "PRIVATE-", "/usr/bin/dash",
                       "1234", "7777", "raw_ref"):
            # Digest may coincidentally contain digits; check fields, not hash.
            projected = dict(result, detection_id="")
            self.assertNotIn(marker, json.dumps(projected))

    def test_invalid_identity_text_rejected(self):
        for bad in ("a\x00b", "a\ud800b", "a\udcffb", "", " host", "host "):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises(ValueError):
                    ServiceIdentity(bad, self.identity.host, self.identity.euid)
                with self.assertRaises(ValueError):
                    ServiceIdentity(self.identity.source_id, bad, self.identity.euid)

    def test_invalid_locator_and_event_id_have_defined_behavior(self):
        for bad in ("a\x00b", "a\ud800b", "a\udcffb"):
            with self.subTest(bad=repr(bad)):
                value = event()
                value["raw_ref"]["record_locator"] = bad
                self.assertIsNone(self.run_rule(value))
                with self.assertRaisesRegex(ValueError, "valid event_id"):
                    self.run_rule(dict(event(), event_id=bad))

    def test_valid_unicode_identity_and_uid_boundaries(self):
        for uid in (1, 4294967294):
            with self.subTest(uid=uid):
                identity = ServiceIdentity("synthetic-구획", "synthetic-호스트", uid)
                value = event()
                value.update(event_id="합성 이벤트", host=identity.host)
                value["source_fields"]["euid"] = uid
                value["raw_ref"] = {"source_id": identity.source_id,
                                    "record_locator": "합성 기록"}
                result = detect_det003(value, identity=identity, detected_at=NOW)
                self.assertEqual(result["event_ids"], ["합성 이벤트"])
                self.assertEqual(result, detect_det003(value, identity=identity, detected_at=NOW))
        for uid in (4294967295, 4294967296):
            with self.assertRaises(ValueError):
                ServiceIdentity("partition", "host", uid)

    def test_matching_event_requires_id_and_utc(self):
        for key, value in (("event_id", ""), ("timestamp", "2026-11-24T00:00:00"),
                           ("timestamp", "not-a-time"), ("schema_version", "2.0")):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    self.run_rule(dict(event(), **{key: value}))


if __name__ == "__main__":
    unittest.main()
