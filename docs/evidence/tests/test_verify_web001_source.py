"""Synthetic, network-free regression tests for immutable WEB-001 source auditing."""
from __future__ import annotations

import csv
import gzip
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from verify_web001_source import (
    BINDING_COLUMNS, main, manifest_summary, scan_archive, utc, verify_binding,
)


def fixture(path: Path, day="2026-10-24", *, alter=False):
    rows = []
    for ts, url in [
        ("17:47:34.176462Z", "/vulnerabilities/sqli/"),
        ("17:47:42.266420Z", "/vulnerabilities/sqli/?id=1&Submit=Submit"),
        ("17:47:48.211365Z", "/vulnerabilities/sqli/?id=1%27&Submit=Submit"),
    ]:
        rows.append({"timestamp": f"{day}T{ts}", "event_type": "http",
                     "http": {"http_method": "GET", "status": 200,
                              "url": url, "fixture_changed": alter}})
    with gzip.open(path, "wb") as f:
        for rec in rows:
            f.write(json.dumps(rec, separators=(",", ":")).encode() + b"\n")


class VerifySourceTests(unittest.TestCase):
    def setUp(self):
        self.ctx = TemporaryDirectory()
        self.addCleanup(self.ctx.cleanup)
        self.root = Path(self.ctx.name)
        self.file = self.root / "eve.json.2.gz"
        fixture(self.file)
        self.scan = scan_archive(
            self.file, utc("2026-10-24T17:46:12Z"), utc("2026-10-24T17:48:05Z")
        )
        self.bind = self.root / "web001-source-binding-v1.csv"
        with self.bind.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=BINDING_COLUMNS)
            writer.writeheader()
            for rec in self.scan["candidates"]:
                writer.writerow({
                    key: rec.get(key, "web001-suricata.jsonl#L1")
                    for key in BINDING_COLUMNS
                })

    def test_three_original_request_signatures_and_timestamp(self):
        self.assertEqual(
            [r["request_kind"] for r in self.scan["candidates"]],
            ["page", "normal", "quote"],
        )
        self.assertEqual(
            [r["raw_line_number"] for r in self.scan["candidates"]], [1, 2, 3]
        )
        self.assertEqual(self.scan["invalid_json_records"], 0)

    def test_binding_checks_byte_identical_archive_and_lines(self):
        self.assertEqual(verify_binding(self.bind, [self.scan], 3), [])

    def test_rotated_same_basename_with_new_date_must_not_match(self):
        fixture(self.file, day="2026-10-31")
        newer = scan_archive(
            self.file, utc("2026-10-24T17:46:12Z"), utc("2026-10-24T17:48:05Z")
        )
        self.assertNotEqual(self.scan["archive_sha256"], newer["archive_sha256"])
        self.assertNotEqual(verify_binding(self.bind, [newer], 3), [])

    def test_archive_change_detected_even_if_filename_and_date_stay_same(self):
        fixture(self.file, alter=True)
        newer = scan_archive(
            self.file, utc("2026-10-24T17:46:12Z"), utc("2026-10-24T17:48:05Z")
        )
        self.assertEqual(len(newer["candidates"]), 3)
        self.assertNotEqual(verify_binding(self.bind, [newer], 3), [])

    def test_missing_or_modified_binding_row_fails(self):
        with self.bind.open(encoding="utf-8") as file:
            lines = list(csv.DictReader(file))
        lines[1]["raw_line_number"] = "88"
        with self.bind.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=BINDING_COLUMNS)
            writer.writeheader()
            writer.writerows(lines)
        self.assertNotEqual(verify_binding(self.bind, [self.scan], 3), [])

    def test_legacy_manifest_without_hash_is_inventory_only(self):
        legacy = self.root / "old-manifest.csv"
        legacy.write_text(
            "record_locator,timestamp\n"
            "eve.json.2.gz#L1,2026-10-24T17:47:34Z\n",
            encoding="utf-8",
        )
        summary = manifest_summary(legacy)
        self.assertFalse(summary["immutable_archive_binding_present"])
        self.assertEqual(
            summary["status"], "schema_inventory_only_not_evidence_verified"
        )

    def test_cli_exit_code_without_manifest_matches_scan_only(self):
        output = io.StringIO()
        with redirect_stdout(output):
            code = main(["--archive", str(self.file)])
        self.assertEqual(code, 0)
        report = json.loads(output.getvalue())
        self.assertFalse(report["external_original_authenticity_verified"])
        self.assertEqual(report["status"], "CANDIDATES_FOUND_NOT_SOURCE_VERIFIED")


if __name__ == "__main__":
    unittest.main()
