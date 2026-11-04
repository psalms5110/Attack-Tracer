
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
    def run_cli(self, output_dir: Path) -> int:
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


if __name__ == "__main__":
    unittest.main()
