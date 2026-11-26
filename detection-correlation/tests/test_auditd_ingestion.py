"""Native RAW/ENRICHED synthetic fixtures; no claim of actual Lab capture."""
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
        for raw in (RAW + " euid=1234", RAW + " invalid", RAW + "\x1d",
                    RAW.replace("success=yes", "success=maybe"),
                    RAW.replace('exe="/usr/bin/dash"', 'exe="relative"')):
            with self.assertRaises(AuditdParseError):
                parse_auditd_line(raw)

    def test_enriched_exec_matches_raw_and_ignores_names(self):
        enriched = RAW + '\x1dARCH=x86_64 SYSCALL=execve EUID="PRIVATE-NAME"'
        self.assertEqual(parse_auditd_line(enriched), parse_auditd_line(RAW))
        self.assertEqual(normalized(enriched), normalized())
        self.assertNotIn("PRIVATE-NAME", repr(normalized(enriched)))
        self.assertEqual(detect_det003(normalized(enriched), identity=IDENTITY)["rule_id"],
                         "DET-003")
        # Conflicting translations do not override the numeric RAW fields.
        altered = RAW.replace("euid=1234", "euid=777")
        self.assertIsNone(detect_det003(
            normalized(altered + '\x1dEUID="reviewed" SYSCALL=execve'), identity=IDENTITY))
        self.assertIsNone(detect_det003(
            normalized(RAW.replace("success=yes", "success=no") + "\x1dSUCCESS=yes"),
            identity=IDENTITY))

    def test_enrichment_cannot_repair_missing_or_invalid_raw_fields(self):
        for raw in (RAW.replace("euid=1234 ", ""),
                    RAW.replace("syscall=59", "syscall=execve"),
                    RAW.replace('exe="/usr/bin/dash"', 'exe="/usr/bin/dash')):
            with self.assertRaises(AuditdParseError):
                parse_auditd_line(raw + '\x1dEUID=1234 SYSCALL=execve EXE="/usr/bin/dash"')
        with self.assertRaises(AuditdParseError):
            parse_auditd_line('type=SYSCALL msg=audit(1:1): \x1dARCH=x86_64 SYSCALL=execve')

    def test_malformed_enrichment_boundary(self):
        for suffix in ("\x1d", "\x1d ", "\x1dno-field",
                       "\x1dUID=root\x1dEUID=root", "\x1dUID=root\x00",
                       "\x1dUID=root\tEUID=root", "\x1dUID=root\rEUID=root"):
            with self.subTest(suffix=repr(suffix)):
                with self.assertRaises(AuditdParseError):
                    parse_auditd_line(RAW + suffix)
        with self.assertRaises(AuditdParseError):
            parse_auditd_line(RAW + "\x00\x1dUID=root")

    def test_mixed_native_records_preserve_physical_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "audit.log"
            rows = [
                RAW.replace('exe="/usr/bin/dash"', 'exe="/usr/bin/id"'),
                'type=PATH msg=audit(1795500000.123:42): item=0 name="/tmp/synthetic"\x1dOUID="PRIVATE-NAME"',
                RAW.replace(":42)", ":43)") + '\x1dARCH=x86_64 SYSCALL=execve EUID="PRIVATE-NAME"',
                RAW.replace(":42)", ":44)").replace("syscall=59", "syscall=42")
                + "\x1dARCH=x86_64 SYSCALL=connect",
                'type=SOCKADDR msg=audit(1795500000.123:44): saddr=02000000\x1dSADDR={ saddr_fam=inet }',
                "\x1d",
            ]
            data = ("\n".join(rows) + "\n").encode()
            path.write_bytes(data)
            report = ingest_auditd_file(path, source_id="test-export", host="reviewed-host")
            self.assertEqual(len(report.events), 2)
            self.assertEqual(report.skipped_records, 3)
            self.assertEqual(len(report.errors), 1)
            self.assertTrue(report.errors[0].record_locator.endswith("#L6"))
            self.assertTrue(report.events[1]["raw_ref"]["record_locator"].endswith("#L3"))
            self.assertIsNone(detect_det003(report.events[0], identity=IDENTITY))
            self.assertIsNotNone(detect_det003(report.events[1], identity=IDENTITY))
            self.assertNotIn("PRIVATE-NAME", repr(report))
            self.assertEqual(path.read_bytes(), data)

    def test_raw_enriched_duplicate_identity_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "audit.log"
            path.write_text(RAW + "\n" + RAW + "\x1dEUID=reviewed\n", encoding="utf-8")
            report = ingest_auditd_file(path, source_id="test-export", host="reviewed-host")
            self.assertEqual(report.events, [])
            self.assertEqual(len(report.errors), 2)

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
