"""Synthetic private observations; no real audit IDs or ownership proof."""
import contextlib
import io
import json
import unittest

from app.parsers.auditd import AuditdParseError
from detection_engine.audit_socket_evidence import (
    classify_audit_observations, read_audit_observations, tentative_socket_pairs, main,
)
import test_scenario_b_probe_validation as probe_fixture
from detection_engine.audit_socket_evidence import inspect_preserved_probes

BASE = 'arch=c000003e syscall={number} success={success} exit={result} pid=123 ppid=12 euid=1234 exe="{exe}"'
def call(serial, number, *, success="yes", result=0, args="", exe="/usr/bin/curl", stamp="1795500000.123"):
    return f'type=SYSCALL msg=audit({stamp}:{serial}): ' + BASE.format(
        number=number, success=success, result=result, exe=exe) + args

def address(serial, value="020046A0C00002010000000000000000", stamp="1795500000.123"):
    return f'type=SOCKADDR msg=audit({stamp}:{serial}): saddr={value}\x1dSADDR={{ PRIVATE }}'

SOCKET = call(10, 41, result=4, args=" a0=2 a1=801 a2=6")
CONNECT = call(11, 42, success="no", result=-115, args=" a0=4 a1=ff a2=10")
EXEC = call(9, 59, exe="/usr/bin/dash")
def read(*lines, source="synthetic-export"):
    return read_audit_observations(("\n".join(lines) + "\n").encode(),
                                   source_id=source, host="synthetic-host")


def classify(*lines):
    return classify_audit_observations(("\n".join(lines)+"\n").encode(),
                                       source_id="synthetic-export", host="synthetic-host")


class AuditSocketEvidenceTests(unittest.TestCase):
    def test_native_records_and_pending_connect(self):
        result = read(address(11), EXEC, SOCKET, CONNECT + "\x1dEUID=PRIVATE")
        e, s, c = result["observations"]
        self.assertEqual((e["pid"], e["ppid"], e["kind"]), (123, 12, "execve"))
        self.assertEqual((s["fd"], s["protocol"]), (4, "TCP"))
        self.assertEqual((c["destination_ip"], c["destination_port"], c["outcome"]),
                         ("192.0.2.1", 18080, "in_progress"))
        self.assertEqual(c["record_lines"], [4, 1])
        self.assertNotIn("PRIVATE", json.dumps(result))
        pair, = tentative_socket_pairs(result["observations"])
        self.assertFalse(pair["ownership_verified"])
        self.assertEqual(pair["gap_seconds"], 0)

    def test_connect_return_states(self):
        for success, result, outcome in (("yes", 0, "returned_success"),
                                          ("no", -111, "returned_error")):
            c, = read(call(11, 42, success=success, result=result,
                          args=" a0=4 a1=ff a2=10"), address(11))["observations"]
            self.assertEqual(c["outcome"], outcome)

    def test_unsupported_local_socket_and_auxiliary(self):
        result = read(SOCKET.replace("a0=2", "a0=1"), CONNECT, address(11, "01002F00"),
                      'type=PROCTITLE msg=audit(1795500000.123:11): proctitle=PRIVATE')
        self.assertEqual(result["observations"], [])
        self.assertEqual(result["outside_projection"], 4)

    def test_malformed_or_incomplete_groups(self):
        for lines in ((CONNECT,), (address(11),), (CONNECT, address(11), address(11)),
                      (CONNECT, address(11, "020046A0C0000201")),
                      (CONNECT, address(11, stamp="1795500001.123")),
                      (SOCKET, SOCKET), (CONNECT.replace("success=no", "success=yes"), address(11)),
                      (CONNECT.replace("a2=10", "a2=6e"), address(11))):
            with self.subTest(count=len(lines)):
                with self.assertRaises(AuditdParseError):
                    read(*lines)

    def test_missing_address_classification_never_infers_destination(self):
        failed = CONNECT.replace(":11)", ":12)").replace("exit=-115", "exit=-9")
        # Invalid descriptor can be the reason a syscall failed.
        failed = failed.replace("a0=4", "a0=ffffffffffffffff")
        successful = CONNECT.replace(":11)", ":13)").replace("success=no exit=-115", "success=yes exit=0")
        report = classify(EXEC, SOCKET, CONNECT, failed, successful, address(14))
        self.assertEqual([o["kind"] for o in report["observations"]], ["execve", "socket"])
        self.assertEqual(report["incomplete_groups"], {
            "failed_connect_without_sockaddr": 1,
            "orphan_sockaddr": 1,
            "success_or_pending_connect_without_sockaddr": 2,
        })
        self.assertEqual(report["outside_projection"], 0)
        with self.assertRaises(AuditdParseError):
            read(EXEC, SOCKET, CONNECT, failed, successful, address(14))

    def test_missing_partner_does_not_mask_malformed_evidence(self):
        for rows in ((CONNECT.replace("a2=10", "a2=garbage"),),
                     (CONNECT.replace("a0=4", "a0=ffffffffffffffff"),),
                     (CONNECT.replace("success=no exit=-115", "success=yes exit=2"),),
                     (address(11, "nothex"),), (CONNECT, address(12), address(12))):
            with self.subTest(rows=len(rows)):
                with self.assertRaises(AuditdParseError):
                    classify(*rows)

    def test_failed_connect_not_candidate_but_still_competes(self):
        failed = CONNECT.replace("exit=-115", "exit=-111")
        observations = read(SOCKET, failed, address(11))["observations"]
        self.assertEqual(tentative_socket_pairs(observations), [])
        failed2 = failed.replace(":11)", ":12)")
        observations = read(SOCKET, CONNECT, address(11), failed2, address(12))["observations"]
        self.assertEqual(tentative_socket_pairs(observations), [])

    def test_classification_conserves_nonblank_records(self):
        rows = (EXEC, SOCKET, CONNECT, address(11), address(12),
                'type=PROCTITLE msg=audit(1795500000.123:11): proctitle=PRIVATE')
        report = classify(*rows)
        self.assertEqual(len(rows), report["outside_projection"]
                         + sum(report["incomplete_groups"].values())
                         + sum(len(o["record_lines"]) for o in report["observations"]))

    def test_competing_reuse_and_cross_export_block_pair(self):
        obs = read(SOCKET, CONNECT, address(11))["observations"]
        s, c = obs
        self.assertEqual(len(tentative_socket_pairs(obs)), 1)
        for rows in ([s, c, dict(s, serial=8)], [s, c, dict(c, serial=12)],
                     [s, dict(c, source_id="other")], [s, dict(c, pid=124)],
                     [s, dict(c, serial=9)], [s, dict(c, exe="/usr/bin/other")]):
            self.assertEqual(tentative_socket_pairs(rows), [])

    def test_aarch64_explicit_native_numbers(self):
        rows = read(SOCKET.replace("c000003e syscall=41", "c00000b7 syscall=198"),
                    CONNECT.replace("c000003e syscall=42", "c00000b7 syscall=203"),
                    address(11))["observations"]
        self.assertEqual(len(tentative_socket_pairs(rows)), 1)


class PrivateAuditProbeTests(unittest.TestCase):
    setUp = probe_fixture.ProbeValidationTests.setUp
    write = probe_fixture.ProbeValidationTests.write
    manifest = probe_fixture.ProbeValidationTests.manifest

    def test_incomplete_partition_cli_attention_and_no_pairs(self):
        self.write("audit_host", EXEC + "\n")
        failed = CONNECT.replace(":11)", ":12)").replace("exit=-115", "exit=-9")
        self.write("audit_outbound", "\n".join((SOCKET, CONNECT, address(11), failed))+"\n")
        self.manifest()
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = main(["--evidence-dir", str(self.root), "--auditd-host", self.args["host"]])
        self.assertEqual(rc, 3)
        report = json.loads(out.getvalue())
        self.assertEqual(report["status"], "needs_attention")
        self.assertEqual(report["schema_version"], "1.1")
        self.assertEqual(report["files"]["audit_outbound"]["incomplete_groups"],
                         {"failed_connect_without_sockaddr": 1})
        self.assertEqual(report["files"]["audit_outbound"]["tentative_socket_pairs"], 0)
        self.assertEqual(err.getvalue(), "")
        for marker in (str(self.root), self.args["host"], "192.0.2.1", "/usr/bin/curl"):
            self.assertNotIn(marker, out.getvalue())

    def test_private_inspection_counts_only(self):
        self.write("audit_host", EXEC + "\n")
        self.write("audit_outbound", SOCKET + "\n" + CONNECT + "\n" + address(11) + "\n")
        self.manifest()
        report = inspect_preserved_probes(self.root, host=self.args["host"])
        self.assertEqual(report["files"]["audit_host"]["observations"], {"execve": 1})
        self.assertEqual(report["files"]["audit_outbound"]["tentative_socket_pairs"], 1)
        self.assertFalse(report["socket_ownership_verified"])
        self.assertFalse(report["review_created"])
        for marker in ("192.0.2.1", "synthetic-host", "PRIVATE", "/usr/bin/curl"):
            self.assertNotIn(marker, json.dumps(report))


if __name__ == "__main__":
    unittest.main()
