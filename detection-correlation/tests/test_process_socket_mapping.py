"""Synthetic external witnesses, never actual kernel evidence."""
import copy
import hashlib
import unittest

from detection_engine.process_socket_mapping import compare_process_socket
from detection_engine.audit_socket_evidence import read_audit_observations
from test_audit_socket_evidence import call, address, SOCKET, CONNECT

EXEC = call(9, 59)
SOURCE = "synthetic-audit"
HOST = "synthetic-host"


class ProcessSocketMappingTests(unittest.TestCase):
    def setUp(self):
        self.data = ("\n".join((EXEC, SOCKET, CONNECT, address(11))) + "\n").encode()
        self.evidence = self.make_evidence(self.data)

    def make_evidence(self, data):
        observations = read_audit_observations(data, source_id=SOURCE, host=HOST)["observations"]
        rows = []
        for i, o in enumerate(observations):
            rows.append(dict(serial=o["serial"], kind=o["kind"], pid=o["pid"],
                             ppid=o["ppid"], euid=o["euid"], exe=o["exe"], fd=o.get("fd"),
                             boot_id="00000000-0000-4000-8000-000000000001",
                             pid_namespace=101, network_namespace=202, start_ticks=100,
                             socket_cookie=333 if o.get("fd") is not None else None,
                             observed_at=o["timestamp"], monotonic_ns=1000+i,
                             evidence_ref="synthetic-ref-" + str(i)))
        return dict(schema_version="1.0", run_id="synthetic-run", source_id=SOURCE,
                    host=HOST, audit_sha256=hashlib.sha256(data).hexdigest(), witnesses=rows)

    def compare(self, evidence=None, data=None):
        return compare_process_socket(self.data if data is None else data,
                                      source_id=SOURCE, host=HOST,
                                      evidence=self.evidence if evidence is None else evidence)

    def test_match_and_no_authority(self):
        before = copy.deepcopy(self.evidence)
        report = self.compare()
        c, = report["candidates"]
        self.assertEqual((c["exec_serial"], c["socket_serial"], c["connect_serial"]), (9, 10, 11))
        self.assertEqual(c["connect_outcome"], "in_progress")
        for k in ("external_witness_authenticated", "capture_completeness_verified",
                  "socket_ownership_verified", "flow_mapping_verified", "review_created",
                  "database_written"):
            self.assertFalse(report[k])
        self.assertEqual(before, self.evidence)
        self.assertEqual(report, self.compare(dict(self.evidence, witnesses=list(reversed(before["witnesses"])))))

    def test_digest_scope_and_membership(self):
        for changes in ({"audit_sha256": "0"*64}, {"host": "other"},
                        {"source_id": "other"}, {"run_id": ""},
                        {"witnesses": self.evidence["witnesses"][:-1]},
                        {"witnesses": [self.evidence["witnesses"][0]]*3}):
            with self.subTest(changes=list(changes)):
                with self.assertRaises(ValueError):
                    self.compare(dict(self.evidence, **changes))
        with self.assertRaises(ValueError):
            self.compare(data=self.data+b"\n")

    def test_bad_witness_fields_and_time(self):
        for changes in ({"pid": 124}, {"fd": True}, {"euid": True},
                        {"socket_cookie": 0}, {"observed_at": "2026-01-01T00:00:00Z"},
                        {"evidence_ref": "synthetic-ref-0"}, {"kind": "socket"}):
            evidence = copy.deepcopy(self.evidence)
            evidence["witnesses"][2].update(changes)
            with self.assertRaises(ValueError):
                self.compare(evidence)

    def test_pid_reuse_namespace_and_fd_reuse(self):
        for changes in ({"start_ticks": 101}, {"pid_namespace": 102},
                        {"network_namespace": 203}, {"socket_cookie": 334}):
            evidence = copy.deepcopy(self.evidence)
            evidence["witnesses"][2].update(changes)
            self.assertEqual(self.compare(evidence)["candidates"], [])

    def test_mixed_boot_rejected(self):
        evidence = copy.deepcopy(self.evidence)
        evidence["witnesses"][2]["boot_id"] = "00000000-0000-4000-8000-000000000002"
        with self.assertRaises(ValueError):
            self.compare(evidence)

    def test_monotonic_order_and_window(self):
        for value in (1000, 61_000_001_000):
            evidence = copy.deepcopy(self.evidence)
            evidence["witnesses"][2]["monotonic_ns"] = value
            self.assertEqual(self.compare(evidence)["candidates"], [])

    def test_competing_exec_socket_and_failed_connect(self):
        for lines in ((EXEC, call(8, 59), SOCKET, CONNECT, address(11)),
                      (EXEC, SOCKET, call(12, 41, result=4, args=" a0=2 a1=801 a2=6"),
                       CONNECT, address(11)),
                      (EXEC, SOCKET, CONNECT.replace("exit=-115", "exit=-111"), address(11)),
                      (SOCKET, CONNECT, address(11))):
            data = ("\n".join(lines)+"\n").encode()
            self.assertEqual(self.compare(self.make_evidence(data), data)["candidates"], [])

    def test_independent_socket_cookie_competitor(self):
        other = call(12, 41, result=5, args=" a0=2 a1=801 a2=6").replace("pid=123 ", "pid=124 ")
        data = self.data + (other+"\n").encode()
        self.assertEqual(self.compare(self.make_evidence(data), data)["candidates"], [])


if __name__ == "__main__":
    unittest.main()
