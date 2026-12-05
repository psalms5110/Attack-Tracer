"""Synthetic socket/conntrack witnesses, not actual Lab evidence."""
import copy
import hashlib
import json
import unittest

from detection_engine.socket_flow_mapping import compare_socket_flow, _object_digest
import test_process_socket_mapping as process_fixture

SOURCE, HOST = process_fixture.SOURCE, process_fixture.HOST


class SocketFlowMappingTests(unittest.TestCase):
    def setUp(self):
        process_fixture.ProcessSocketMappingTests.setUp(self)
        self.process = self.evidence
        self.original = dict(src_ip="172.18.0.2", src_port=45000,
                             dst_ip="192.0.2.1", dst_port=18080, protocol="TCP")
        self.reply = dict(src_ip="192.0.2.1", src_port=18080,
                          dst_ip="198.51.100.10", dst_port=51838, protocol="TCP")
        w = self.process["witnesses"][2]
        self.stamp = w["observed_at"]
        self.row = dict(event_type="flow", flow_id=100, in_iface="synthetic-iface",
                        ip_v=4, proto="TCP", src_ip=self.reply["dst_ip"],
                        src_port=self.reply["dst_port"], dest_ip=self.original["dst_ip"],
                        dest_port=self.original["dst_port"], timestamp="2026-11-25T00:41:06Z",
                        flow=dict(start=self.stamp, end=self.stamp))
        # Use the fixture's own timestamp as report time plus 66 seconds.
        from datetime import datetime, timedelta
        self.row["timestamp"] = (datetime.fromisoformat(self.stamp.replace("Z", "+00:00")) +
                                 timedelta(seconds=66)).isoformat()
        self.flow_data = self.encode(self.row)
        self.mapping = dict(connect_serial=w["serial"], boot_id=w["boot_id"],
                            network_namespace=w["network_namespace"], socket_cookie=w["socket_cookie"],
                            observed_at=self.stamp, socket_tuple=self.original, socket_ref="tuple-ref",
                            nat=dict(boot_id=w["boot_id"], network_namespace=999, zone=0,
                                     original=self.original, reply=self.reply, valid_from=self.stamp,
                                     valid_until=self.stamp, evidence_ref="nat-ref"))
        self.scope = dict(schema_version="1.0", run_id=self.process["run_id"],
                          audit_source_id=SOURCE, host=HOST,
                          audit_sha256=hashlib.sha256(self.data).hexdigest(),
                          process_evidence_sha256=_object_digest(self.process),
                          flow_source_id="synthetic-flow", flow_sha256=hashlib.sha256(self.flow_data).hexdigest(),
                          sensor_interface="synthetic-iface", mappings=[self.mapping])

    make_evidence = process_fixture.ProcessSocketMappingTests.make_evidence

    @staticmethod
    def encode(*rows):
        return ("\n".join(json.dumps(r) for r in rows) + "\n").encode()

    def compare(self, scope=None, flow=None, process=None):
        return compare_socket_flow(self.data, self.flow_data if flow is None else flow,
                                   source_id=SOURCE, host=HOST,
                                   process_evidence=self.process if process is None else process,
                                   evidence=self.scope if scope is None else scope)

    def with_flow(self, *rows, scope=None):
        data = self.encode(*rows)
        updated = copy.deepcopy(self.scope if scope is None else scope)
        updated["flow_sha256"] = hashlib.sha256(data).hexdigest()
        return self.compare(updated, data)

    def test_snat_and_delayed_report(self):
        before = copy.deepcopy(self.scope)
        report = self.compare()
        c, = report["candidates"]
        self.assertEqual((c["exec_serial"], c["connect_serial"], c["flow_id"], c["flow_line"]),
                         (9, 11, 100, 1))
        self.assertEqual(c["mapping_type"], "source_nat")
        for k in ("external_witness_authenticated", "capture_completeness_verified",
                  "socket_ownership_verified", "nat_mapping_verified", "flow_mapping_verified",
                  "review_created", "database_written"):
            self.assertFalse(report[k])
        self.assertEqual(self.scope, before)

    def test_direct_or_missing_nat(self):
        scope = copy.deepcopy(self.scope)
        scope["mappings"][0]["nat"] = None
        self.assertEqual(self.compare(scope)["blockers"], {"sensor_tuple_missing": 1})
        row = dict(self.row, src_ip=self.original["src_ip"], src_port=self.original["src_port"])
        c, = self.with_flow(row, scope=scope)["candidates"]
        self.assertEqual(c["mapping_type"], "direct")

    def test_scope_and_digest(self):
        for changes in ({"run_id": "other"}, {"flow_source_id": SOURCE},
                        {"flow_sha256": "0"*64}, {"process_evidence_sha256": "0"*64},
                        {"audit_sha256": "0"*64}, {"host": "other"}):
            with self.assertRaises(ValueError):
                self.compare(dict(self.scope, **changes))
        with self.assertRaises(ValueError):
            self.compare(flow=self.flow_data+b"\n")

    def test_socket_identity_and_destination(self):
        for changes in ({"socket_cookie": 334}, {"network_namespace": 203},
                        {"socket_ref": self.process["witnesses"][0]["evidence_ref"]},
                        {"socket_tuple": dict(self.original, dst_port=999)},
                        {"observed_at": "2026-01-01T00:00:00Z"}):
            scope = copy.deepcopy(self.scope)
            scope["mappings"][0].update(changes)
            with self.assertRaises(ValueError):
                self.compare(scope)

    def test_invalid_nat_and_dnat(self):
        for changes in ({"original": dict(self.original, src_port=1)},
                        {"reply": dict(self.reply, src_port=999)},
                        {"reply": dict(self.reply, dst_ip=self.original["src_ip"],
                                       dst_port=self.original["src_port"])},
                        {"boot_id": "different"}, {"zone": True}):
            scope = copy.deepcopy(self.scope)
            scope["mappings"][0]["nat"].update(changes)
            with self.assertRaises(ValueError):
                self.compare(scope)

    def test_flow_time_and_nat_interval(self):
        from datetime import datetime, timedelta
        later = (datetime.fromisoformat(self.stamp.replace("Z", "+00:00")) +
                 timedelta(seconds=5)).isoformat()
        result = self.with_flow(dict(self.row, flow=dict(start=later, end=later)))
        self.assertEqual(result["blockers"], {"flow_start_outside_window": 1})
        result = self.with_flow(dict(self.row, flow=dict(start=self.stamp, end=later)))
        self.assertEqual(result["blockers"], {"nat_interval_not_covering_flow": 1})

    def test_duplicate_flows_and_wrong_interface(self):
        result = self.with_flow(self.row, dict(self.row, flow_id=101))
        self.assertEqual(result["blockers"], {"competing_tuple_or_flow": 1})
        for rows in ((self.row, self.row), (dict(self.row, in_iface="other"),),
                     (dict(self.row, flow={}),)):
            with self.assertRaises(ValueError):
                self.with_flow(*rows)

    def test_missing_mapping_and_replay(self):
        self.assertEqual(self.compare(dict(self.scope, mappings=[]))["blockers"],
                         {"missing_tuple_witness": 1})
        process = copy.deepcopy(self.process)
        process["witnesses"][2]["start_ticks"] += 1
        scope = dict(self.scope, process_evidence_sha256=_object_digest(process))
        result = self.compare(scope, process=process)
        self.assertEqual(result["candidates"], [])
        self.assertEqual(result["blockers"], {"process_socket_candidate_missing": 1})

    def test_nonflow_not_promoted_and_duplicate_json_rejected(self):
        report = self.with_flow(dict(self.row, event_type="http"), self.row)
        self.assertEqual(report["outside_projection"], 1)
        self.assertEqual(report["candidates"][0]["flow_line"], 2)
        data = b'{"event_type":"flow","event_type":"http"}\n'
        scope = dict(self.scope, flow_sha256=hashlib.sha256(data).hexdigest())
        with self.assertRaises(ValueError):
            self.compare(scope, data)


if __name__ == "__main__":
    unittest.main()
