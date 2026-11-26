"""Synthetic shape of independent probes; not the actual private exports."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest

from detection_engine.scenario_b_probe_validation import FILES, validate_probes, main
from test_auditd_ingestion import RAW


class ProbeValidationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.args = dict(host="synthetic-host", euid=1234,
                         internal_ip="192.0.2.10", external_ip="198.51.100.20", port=18080)
        common = dict(timestamp="2026-10-14T12:49:30.3+0000", flow_id=1,
                      src_ip=self.args["internal_ip"], src_port=45000,
                      dest_ip=self.args["external_ip"], dest_port=18080, proto="TCP")
        http = dict(common, event_type="http", http=dict(http_method="GET", url="/", status=200))
        flow = dict(common, event_type="flow", timestamp="2026-10-14T12:50:36+0000",
                    flow=dict(start="2026-10-14T12:49:30+0000", end="2026-10-14T12:49:30.5+0000"))
        inbound = dict(http, src_ip=common["dest_ip"], dest_ip=common["src_ip"],
                       dest_port=80, http=dict(http["http"], status=302))
        aux = 'type=PATH msg=audit(1795500000.123:42): item=0 name="/PRIVATE-PATH"\x1dOUID="PRIVATE-NAME"'
        rows = {
            "nginx_inbound": ['192.0.2.20 - - [14/Oct/2026:12:49:30 +0000] "GET / HTTP/1.1" 302 0 "-" "test"'],
            "suricata_inbound": [json.dumps(e) for e in (
                inbound, dict(inbound, event_type="flow"), dict(inbound, event_type="fileinfo"),
                dict(inbound, event_type="alert"))],
            "suricata_outbound": [json.dumps(e) for e in (http, flow, dict(http, event_type="fileinfo"))],
            "audit_host": [RAW.replace("/usr/bin/dash", "/usr/bin/id"), RAW.replace(":42)", ":43)") +
                           '\x1dEUID="PRIVATE-NAME"'] + [aux] * 12,
            "audit_outbound": [RAW.replace("syscall=59", "syscall=42") +
                               "\x1dSYSCALL=connect"] + [aux] * 6,
        }
        for key, lines in rows.items():
            self.write(key, "\n".join(lines) + "\n")
        self.manifest()

    def write(self, key, value):
        path = self.root / FILES[key]
        path.write_text(value, encoding="utf-8")
        path.chmod(0o600)

    def manifest(self):
        path = self.root / "SHA256SUMS"
        path.write_text("".join(hashlib.sha256((self.root / name).read_bytes()).hexdigest() +
                                "  /synthetic/private/" + name + "\n" for name in FILES.values()))
        path.chmod(0o600)

    def run_probe(self):
        return validate_probes(self.root, **self.args)

    def test_expected_counts_and_private_summary(self):
        report = self.run_probe()
        self.assertEqual(report["status"], "expected_probe_results")
        self.assertEqual(report["detections"], {"DET-001": 0, "DET-002": 0, "DET-003": 1, "DET-004": 1})
        self.assertEqual(report["outbound_report_delay_seconds"], 65.5)
        self.assertFalse(report["incident_created"])
        self.assertFalse(report["database_written"])
        for marker in ("PRIVATE", "192.0.2.10", "198.51.100.20", "synthetic-host", str(self.root)):
            self.assertNotIn(marker, json.dumps(report))

    def test_checksum_or_permissions_rejected(self):
        path = self.root / FILES["audit_host"]
        path.chmod(0o644)
        with self.assertRaises(ValueError):
            self.run_probe()
        path.chmod(0o600)
        self.write("audit_host", "tampered\n")
        with self.assertRaises(ValueError):
            self.run_probe()

    def test_parse_error_blocks_rules_and_cli_reports_attention(self):
        self.write("nginx_inbound", "PRIVATE-INVALID\n")
        self.manifest()
        report = self.run_probe()
        self.assertEqual(report["status"], "needs_attention")
        self.assertIsNone(report["detections"])
        self.assertEqual(report["files"]["nginx_inbound"]["ingestion_errors"], 1)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            rc = main(["--evidence-dir", str(self.root), "--auditd-host", self.args["host"],
                       "--service-euid", str(self.args["euid"]), "--internal-ip", self.args["internal_ip"],
                       "--external-ip", self.args["external_ip"], "--port", str(self.args["port"])])
        self.assertEqual(rc, 3)
        self.assertNotIn("PRIVATE-INVALID", output.getvalue())

    def test_wrong_endpoint_not_pass(self):
        self.args["port"] = 18081
        report = self.run_probe()
        self.assertEqual(report["status"], "needs_attention")
        self.assertEqual(report["detections"]["DET-004"], 0)


if __name__ == "__main__":
    unittest.main()
