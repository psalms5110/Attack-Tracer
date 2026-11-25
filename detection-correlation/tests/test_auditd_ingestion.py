"""RAW-format synthetic fixtures; no claim of actual Lab capture."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from app.parsers.auditd import AuditdParseError, parse_auditd_line
from app.normalizers.auditd import normalize_auditd
from app.normalizers.common_event import NormalizationError
from app.ingestion.auditd import ingest_auditd_file
from detection_engine.host import ServiceIdentity, detect_det003

RAW = ('type=SYSCALL msg=audit(1795500000.123:42): arch=c000003e syscall=59 '
       'success=yes exit=0 uid=777 euid=1234 auid=888 comm="dash" '
       'exe="/usr/bin/dash" key="process_execution"')
IDENTITY = ServiceIdentity("test-export", "reviewed-host", 1234)

def normalized(raw=RAW, **changes):
    args = dict(event_id="evt_synthetic", source_id="test-export",
                record_locator="audit.log#L1", host="reviewed-host")
    args.update(changes)
    return normalize_auditd(parse_auditd_line(raw), **args)

class AuditdIngestionTests(unittest.TestCase):
    def test_parser_and_detector_contract(self):
        event = normalized()
        self.assertEqual(event["source_fields"]["syscall"], "execve")
        self.assertEqual(event["source_fields"]["euid"], 1234)
        self.assertEqual(event["process"], "/usr/bin/dash")
        self.assertTrue(event["source_fields"]["success"])
        self.assertTrue(event["timestamp"].endswith(".123Z"))
        self.assertIsNone(event["user"])
        self.assertIsNone(event["raw_event"])
        result = detect_det003(event, identity=IDENTITY)
        self.assertEqual(result["rule_id"], "DET-003")
        self.assertEqual(result["assessment"], "suspicious_activity")
        from jsonschema import Draft202012Validator
        root = Path(__file__).resolve().parents[2]
        for name, item in (("common-event", event), ("detection-result", result)):
            schema = json.loads((root / "docs/specs/schemas" / (name + ".schema.json")).read_text())
            Draft202012Validator(schema).validate(item)

    def test_abi_mapping(self):
        for arch, number, expected in (("c000003e", 322, "execveat"),
                                        ("c00000b7", 221, "execve"),
                                        ("c00000b7", 281, "execveat")):
            raw = RAW.replace("c000003e", arch).replace("syscall=59", f"syscall={number}")
            self.assertEqual(normalized(raw)["source_fields"]["syscall"], expected)
        with self.assertRaises(AuditdParseError):
            parse_auditd_line(RAW.replace("c000003e", "40000003"))

    def test_wrong_abi_does_not_guess(self):
        self.assertIsNone(parse_auditd_line(RAW.replace("c000003e", "c00000b7")))
        self.assertIsNone(parse_auditd_line(RAW.replace("syscall=59", "syscall=2")))

    def test_failed_execution_and_non_shell(self):
        for raw in (RAW.replace("success=yes", "success=no"),
                    RAW.replace("/usr/bin/dash", "/usr/bin/python3"),
                    RAW.replace("euid=1234", "euid=777")):
            self.assertIsNone(detect_det003(normalized(raw), identity=IDENTITY))

    def test_no_uid_or_comm_fallback(self):
        for raw in (RAW.replace("euid=1234 ", ""), RAW.replace('exe="/usr/bin/dash" ', ""),
                    RAW.replace("success=yes ", ""), RAW.replace("euid=1234", "euid=4294967295")):
            with self.assertRaises(AuditdParseError):
                parse_auditd_line(raw)

    def test_hex_executable(self):
        raw = RAW.replace('"/usr/bin/dash"', "/usr/bin/dash".encode().hex())
        self.assertEqual(normalized(raw)["process"], "/usr/bin/dash")

    def test_duplicate_and_malformed_fields(self):
        for raw in (RAW + " euid=1234", RAW + " invalid", RAW + "\x1dUID=root",
                    RAW.replace("success=yes", "success=maybe"),
                    RAW.replace('exe="/usr/bin/dash"', 'exe="relative"')):
            with self.assertRaises(AuditdParseError):
                parse_auditd_line(raw)

    def test_csv_not_raw_and_auxiliary_skipped(self):
        with self.assertRaises(AuditdParseError):
            parse_auditd_line("2026-10-15 12:00:01,execve,33,sh,id")
        self.assertIsNone(parse_auditd_line(
            'type=EXECVE msg=audit(1795500000.123:42): argc=1 a0="dash"'))

    def test_reviewed_host_and_partition(self):
        with self.assertRaises(NormalizationError):
            normalized("node=other " + RAW)
        self.assertEqual(normalized("node=reviewed-host " + RAW)["host"], "reviewed-host")
        self.assertIsNone(detect_det003(normalized(host="other"), identity=IDENTITY))
        self.assertIsNone(detect_det003(normalized(source_id="other"), identity=IDENTITY))

    def test_normalizer_rejects_altered_types(self):
        parsed = parse_auditd_line(RAW)
        for field, value in (("euid", True), ("success", "yes"), ("syscall", "execveat")):
            bad = dict(parsed, **{field: value})
            with self.assertRaises(NormalizationError):
                normalize_auditd(bad, event_id="e", source_id="s", record_locator="l", host="h")

    def test_ingestion_trace_and_private_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "audit.log"
            path.write_text(RAW + "\n" +
                'type=EXECVE msg=audit(1795500000.123:42): argc=1 a0="PRIVATE-ARG"\n' +
                RAW.replace(":42)", ":43)").replace("success=yes", "success=PRIVATE-INVALID") +
                "\n" + RAW.replace(":42)", ":44)") + "\n", encoding="utf-8")
            report = ingest_auditd_file(path, source_id="test-export", host="reviewed-host")
            self.assertEqual(len(report.events), 2)
            self.assertEqual(len(report.errors), 1)
            self.assertTrue(report.events[1]["raw_ref"]["record_locator"].endswith("#L4"))
            self.assertEqual(report.events, ingest_auditd_file(
                path, source_id="test-export", host="reviewed-host").events)
            self.assertNotIn("PRIVATE-", repr(report))
            self.assertTrue(all(detect_det003(e, identity=IDENTITY) for e in report.events))

    def test_duplicate_event_records_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "audit.log"
            path.write_text(RAW + "\n" + RAW + "\n", encoding="utf-8")
            report = ingest_auditd_file(path, source_id="test-export", host="reviewed-host")
            self.assertEqual(report.events, [])
            self.assertEqual(len(report.errors), 2)

    def test_cli_jsonl_feeds_det003_without_inventing_fields(self):
        import contextlib
        import io
        from app.ingestion.cli import main
        root = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            source = base / "audit.log"
            source.write_text(RAW + "\n" + RAW.replace(":42)", ":43)").replace(
                "success=yes", "success=no") + "\n", encoding="utf-8")
            output = base / "reports"
            with contextlib.redirect_stdout(io.StringIO()):
                result = main([
                    "--nginx", str(root / "lab/samples/nginx/baseline-001.log"),
                    "--suricata", str(root / "lab/samples/suricata/baseline-001.jsonl"),
                    "--nginx-source-id", "test-nginx", "--suricata-source-id", "test-suricata",
                    "--auditd", str(source), "--auditd-source-id", "test-export",
                    "--auditd-host", "reviewed-host", "--output-dir", str(output),
                ])
            self.assertEqual(result, 0)
            events = [json.loads(line) for line in (output / "events-auditd.jsonl").read_text().splitlines()]
            self.assertEqual(len(events), 2)
            findings = [detect_det003(event, identity=IDENTITY) for event in events]
            self.assertEqual(findings[0]["event_ids"], [events[0]["event_id"]])
            self.assertIsNone(findings[1])

if __name__ == "__main__":
    unittest.main()
