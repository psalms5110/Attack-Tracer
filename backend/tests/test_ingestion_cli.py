
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from app.ingestion.cli import main


PROJECT_ROOT = Path(__file__).resolve().parents[2]
NGINX_SAMPLE = PROJECT_ROOT / "lab" / "samples" / "nginx" / "baseline-001.log"
SURICATA_SAMPLE = (
    PROJECT_ROOT / "lab" / "samples" / "suricata" / "baseline-001.jsonl"
)


class TestIngestionCLI(unittest.TestCase):
    def run_cli(self, output_dir: Path, extra=()) -> int:
        return main(
            [
                "--nginx",
                str(NGINX_SAMPLE),
                "--suricata",
                str(SURICATA_SAMPLE),
                "--nginx-source-id",
                "baseline-001-nginx",
                "--suricata-source-id",
                "baseline-001-suricata",
                "--output-dir",
                str(output_dir),
                *extra,
            ]
        )

    def test_ingests_baseline_and_writes_four_reports(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir) / "reports"
            stdout = io.StringIO()

            with contextlib.redirect_stdout(stdout):
                result = self.run_cli(output_dir)

            self.assertEqual(result, 0)

            expected_files = [
                "events-nginx.jsonl",
                "errors-nginx.jsonl",
                "events-suricata.jsonl",
                "errors-suricata.jsonl",
            ]
            for name in expected_files:
                self.assertTrue((output_dir / name).is_file(), name)

            nginx_events = [
                json.loads(line)
                for line in (output_dir / "events-nginx.jsonl")
                .read_text(encoding="utf-8")
                .splitlines()
            ]
            suricata_events = [
                json.loads(line)
                for line in (output_dir / "events-suricata.jsonl")
                .read_text(encoding="utf-8")
                .splitlines()
            ]

            self.assertEqual(len(nginx_events), 9)
            self.assertEqual(len(suricata_events), 9)
            self.assertEqual(
                (output_dir / "errors-nginx.jsonl")
                .read_text(encoding="utf-8"),
                "",
            )
            self.assertEqual(
                (output_dir / "errors-suricata.jsonl")
                .read_text(encoding="utf-8"),
                "",
            )

            output = stdout.getvalue()
            self.assertIn("수집 성공: 9", output)
            self.assertIn("수집 실패: 0", output)

    def test_refuses_to_overwrite_existing_output(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            existing_file = output_dir / "events-nginx.jsonl"
            existing_file.write_text("keep this\n", encoding="utf-8")

            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                result = self.run_cli(output_dir)

            self.assertEqual(result, 1)
            self.assertEqual(
                existing_file.read_text(encoding="utf-8"),
                "keep this\n",
            )
            self.assertIn("already exist", stderr.getvalue())

    @staticmethod
    def write_audit(root):
        path = root / "audit.log"
        raw = ('type=SYSCALL msg=audit(1795500000.123:42): arch=c000003e syscall=59 '
               'success=yes exit=0 euid=1234 exe="/usr/bin/dash" key="process_execution"')
        path.write_text(
            raw + "\n"
            + 'type=EXECVE msg=audit(1795500000.123:42): argc=1 a0="PRIVATE-ARG"\n'
            + raw.replace(":42)", ":43)").replace("success=yes", "success=PRIVATE-INVALID") + "\n"
            + raw.replace(":42)", ":44)").replace("syscall=59", "syscall=2") + "\n",
            encoding="utf-8",
        )
        return path, ["--auditd", str(path), "--auditd-source-id", "reviewed-audit",
                      "--auditd-host", "reviewed-host"]

    def test_optional_auditd_publishes_six_reports_and_counts(self):
        from jsonschema import Draft202012Validator
        from app.ingestion.event_identity import generate_event_id
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            path, extra = self.write_audit(root)
            output = root / "reports"
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                self.assertEqual(self.run_cli(output, extra), 0)
            self.assertEqual({p.name for p in output.iterdir()}, {
                "events-nginx.jsonl", "errors-nginx.jsonl",
                "events-suricata.jsonl", "errors-suricata.jsonl",
                "events-auditd.jsonl", "errors-auditd.jsonl",
            })
            events = [json.loads(line) for line in (output / "events-auditd.jsonl").read_text().splitlines()]
            errors = [json.loads(line) for line in (output / "errors-auditd.jsonl").read_text().splitlines()]
            self.assertEqual(len(events), 1)
            self.assertEqual(len(errors), 1)
            event = events[0]
            schema = json.loads((PROJECT_ROOT / "docs/specs/schemas/common-event.schema.json").read_text())
            Draft202012Validator(schema).validate(event)
            self.assertEqual(event["event_id"], generate_event_id("reviewed-audit", "line:1"))
            self.assertEqual(event["raw_ref"]["record_locator"], "audit.log#L1")
            self.assertIsNone(event["raw_event"])
            self.assertEqual(event["host"], "reviewed-host")
            self.assertEqual(event["source_fields"]["euid"], 1234)
            self.assertEqual(errors[0]["record_locator"], "audit.log#L3")
            self.assertNotIn("PRIVATE-", json.dumps([events, errors]))
            self.assertIn("auditd 수집 성공: 1", stdout.getvalue())
            self.assertIn("auditd 수집 실패: 1", stdout.getvalue())
            self.assertIn("auditd 지원 범위 외 기록: 2", stdout.getvalue())
            other = root / "repeat"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(self.run_cli(other, extra), 0)
            self.assertEqual((other / "events-auditd.jsonl").read_bytes(),
                             (output / "events-auditd.jsonl").read_bytes())

    def test_partial_auditd_options_fail_before_creating_output(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "reports"
            for extra in (["--auditd", "missing.log"], ["--auditd-host", "host"],
                          ["--auditd-source-id", "source"]):
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm:
                    self.run_cli(output, extra)
                self.assertEqual(cm.exception.code, 2)
                self.assertFalse(output.exists())

    def test_duplicate_source_id_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            _, extra = self.write_audit(root)
            extra[3] = "baseline-001-nginx"
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm:
                self.run_cli(root / "reports", extra)
            self.assertEqual(cm.exception.code, 2)
            self.assertFalse((root / "reports").exists())

    def test_auditd_missing_file_does_not_publish_other_reports(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            _, extra = self.write_audit(root)
            extra[1] = str(root / "missing.log")
            output = root / "reports"
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(self.run_cli(output, extra), 1)
            self.assertEqual(list(output.iterdir()), [])

    def test_existing_auditd_report_prevents_all_publication(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            _, extra = self.write_audit(root)
            output = root / "reports"
            output.mkdir()
            existing = output / "errors-auditd.jsonl"
            existing.write_text("keep\n")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(self.run_cli(output, extra), 1)
            self.assertEqual(list(output.iterdir()), [existing])
            self.assertEqual(existing.read_text(), "keep\n")


if __name__ == "__main__":
    unittest.main()
