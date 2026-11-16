"""Synthetic-only tests for the WEB-001 archive-to-Event provenance bridge."""
from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import stat
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from verify_web001_chain import AuditFailure, main, verify, generate_event_id

TIMES_N = ["2026-10-24T17:47:34Z",
           "2026-10-24T17:47:42Z",
           "2026-10-24T17:47:48Z"]
TIMES_S = ["2026-10-24T17:47:34.176462Z",
           "2026-10-24T17:47:42.266420Z",
           "2026-10-24T17:47:48.211365Z"]
URIS = ["/vulnerabilities/sqli/",
        "/vulnerabilities/sqli/?id=1&Submit=Submit",
        "/vulnerabilities/sqli/?id=1%27&Submit=Submit"]
LINES_N = [23, 24, 25]
LINES_S = [72911, 72914, 72917]


def nginx_record(i: int, *, uri: str | None = None) -> bytes:
    hh = ["34", "42", "48"][i]
    req = uri if uri is not None else URIS[i]
    return (
        f'192.0.2.10 - - [24/Oct/2026:17:47:{hh} +0000] '
        f'"GET {req} HTTP/1.1" 200 10 "-" "synthetic-test"\n'
    ).encode()


def suricata_record(i: int, *, uri: str | None = None) -> bytes:
    obj = {
        "timestamp": TIMES_S[i],
        "event_type": "http",
        "http": {
            "http_method": "GET",
            "url": uri if uri is not None else URIS[i],
            "status": 200,
        },
        "src_ip": "192.0.2.10",
    }
    return (json.dumps(obj) + "\n").encode()


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ChainTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.base = self.root / "private"
        self.base.mkdir(mode=0o700)
        (self.base / "detection-results").mkdir()
        self.archives = {
            "nginx": self.root / "web001-nginx-20261024.gz",
            "suricata": self.root / "web001-suricata-20261024.gz",
        }
        with (self.base / "web001-manifest.csv").open(
            "w", encoding="utf-8", newline=""
        ) as stream:
            writer = csv.DictWriter(
                stream,
                fieldnames=[
                    "step", "nginx_time_utc", "suricata_time_utc",
                    "method", "path", "status", "nginx_original_locator",
                    "suricata_original_locator",
                ],
            )
            writer.writeheader()
            for i in range(3):
                writer.writerow({
                    "step": f"step-{i + 1}",
                    "nginx_time_utc": TIMES_N[i],
                    "suricata_time_utc": TIMES_S[i],
                    "method": "GET",
                    "path": URIS[i],
                    "status": "200",
                    "nginx_original_locator": f"access.log.4.gz:line:{LINES_N[i]}",
                    "suricata_original_locator": f"eve.json.2.gz:line:{LINES_S[i]}",
                })
        self.make_input("nginx")
        self.make_input("suricata")
        self.make_archive("nginx")
        self.make_archive("suricata")

    def make_input(self, source, modern=False):
        ext = "log" if source == "nginx" else "jsonl"
        builder = nginx_record if source == "nginx" else suricata_record
        with (self.base / f"web001-{source}.{ext}").open("wb") as stream:
            for i in range(3):
                stream.write(builder(i))
        with (self.base / "detection-results" /
              f"events-{source}.jsonl").open("w", encoding="utf-8") as stream:
            for i in range(3):
                sid = f"WEB-001-{source}"
                event = {
                    "event_id": generate_event_id(sid, f"line:{i + 1}"),
                    "source_type": source,
                    "timestamp": (TIMES_N if source == "nginx" else TIMES_S)[i],
                    "event_action": "http_request",
                    "raw_ref": {
                        "source_id": sid,
                        "record_locator": (f"web001-{source}.{ext}#L{i + 1}"
                                           if modern else f"line:{i + 1}"),
                    },
                    "http": {
                        "method": "GET",
                        "url_path": URIS[i],
                        "status_code": 200,
                    },
                }
                stream.write(json.dumps(event) + "\n")

    def make_archive(self, source, changed=None):
        locations = LINES_N if source == "nginx" else LINES_S
        builder = nginx_record if source == "nginx" else suricata_record
        fake = {pos: builder(i, uri=changed if changed and i == 2 else None)
                for i, pos in enumerate(locations)}
        with gzip.open(self.archives[source], "wb") as stream:
            for line_no in range(1, max(locations) + 1):
                stream.write(fake.get(line_no, b'{"event_type":"flow"}\n'))

    def test_legacy_line_locators_and_six_archived_records_match(self):
        report = verify(self.base, self.archives, None)
        self.assertEqual(report["status"], "OFFLINE_CHAIN_VERIFIED_API_NOT_TESTED")
        self.assertEqual(report["original_record_checks"], 6)
        self.assertEqual(report["event_identity_checks"], 6)
        self.assertEqual(len({x["event_id"] for x in report["links"]}), 6)
        self.assertEqual(
            [x["raw_line_number"] for x in report["links"] if x["source_type"] == "suricata"],
            LINES_S,
        )

    def test_current_basename_line_locators_also_accepted(self):
        self.make_input("nginx", modern=True)
        self.make_input("suricata", modern=True)
        self.assertEqual(len(verify(self.base, self.archives, None)["links"]), 6)

    def test_changed_original_http_record_is_rejected(self):
        self.make_archive("suricata", changed="/vulnerabilities/sqli/?id=9")
        with self.assertRaises(AuditFailure):
            verify(self.base, self.archives, None)

    def test_changed_event_id_is_rejected(self):
        path = self.base / "detection-results/events-nginx.jsonl"
        rows = path.read_text().splitlines()
        ev = json.loads(rows[0])
        ev["event_id"] = "evt_wrong"
        rows[0] = json.dumps(ev)
        path.write_text("\n".join(rows) + "\n")
        with self.assertRaisesRegex(AuditFailure, "EVENT_IDENTITY_MISMATCH"):
            verify(self.base, self.archives, None)

    def test_mismatching_event_locator_is_rejected(self):
        path = self.base / "detection-results/events-suricata.jsonl"
        rows = path.read_text().splitlines()
        ev = json.loads(rows[1])
        ev["raw_ref"]["record_locator"] = "eve.json.2.gz:line:72914"
        rows[1] = json.dumps(ev)
        path.write_text("\n".join(rows) + "\n")
        with self.assertRaisesRegex(AuditFailure, "EVENT_LOCATOR_MISMATCH"):
            verify(self.base, self.archives, None)

    def test_actual_api_is_not_assumed_without_opt_in(self):
        with patch("verify_web001_chain.inspect_evidence_api") as api:
            report = verify(self.base, self.archives, None)
        api.assert_not_called()
        self.assertEqual(report["api_evidence_reference_checks"], 0)

    def test_api_reference_check_only_after_explicit_loopback_request(self):
        with patch("verify_web001_chain.inspect_evidence_api", return_value=6) as api:
            report = verify(self.base, self.archives, "http://127.0.0.1:8000")
        api.assert_called_once()
        self.assertEqual(report["api_evidence_reference_checks"], 6)
        self.assertFalse(report["api_resolves_archived_file"])

    def test_cli_writes_private_json_and_refuses_overwrite(self):
        target = self.base / "web001-evidence-bridge-v1.json"
        cmd = [
            "--base-dir", str(self.base),
            "--nginx-archive", str(self.archives["nginx"]),
            "--suricata-archive", str(self.archives["suricata"]),
            "--expected-nginx-sha256", _sha(self.archives["nginx"]),
            "--expected-suricata-sha256", _sha(self.archives["suricata"]),
            "--output", str(target),
        ]
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(cmd), 0)
        result = json.loads(target.read_text())
        self.assertEqual(len(result["links"]), 6)
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o600)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(cmd), 2)
        self.assertEqual(len(json.loads(target.read_text())["links"]), 6)

    def test_tampered_archive_is_rejected_against_pinned_hash(self):
        pins = {source: _sha(path) for source, path in self.archives.items()}
        self.make_archive("suricata", changed="/vulnerabilities/sqli/?id=9")
        with self.assertRaisesRegex(AuditFailure, "ARCHIVE_SHA256_MISMATCH"):
            verify(self.base, self.archives, None, pins)

    def test_verified_archive_hash_pin_passes(self):
        pins = {source: _sha(path) for source, path in self.archives.items()}
        report = verify(self.base, self.archives, None, pins)
        self.assertTrue(report["archive_hash_pin_verified"])

    def test_unexpected_original_line_or_time_fails(self):
        p = self.base / "web001-manifest.csv"
        contents = p.read_text()
        p.write_text(contents.replace("eve.json.2.gz:line:72917",
                                      "eve.json.2.gz:line:72918"))
        with self.assertRaises(AuditFailure):
            verify(self.base, self.archives, None)


if __name__ == "__main__":
    unittest.main()
