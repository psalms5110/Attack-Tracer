"""Synthetic direct-child creation evidence and bridge regression."""
import copy
import hashlib
import unittest
from datetime import datetime, timedelta, timezone

from detection_engine.child_flow_mapping import compare_child_flow
from detection_engine.mapping_review_bridge import prepare_mapping_review, analyze_mapping_reviewed_run
from detection_engine.scenario_b_raw_workflow import prepare_raw_exports
from detection_engine.scenario_b_replay import _digest
from detection_engine.socket_flow_mapping import _object_digest
import test_mapping_review_bridge as bridge_fixture
import test_process_socket_mapping as process_fixture
from test_audit_socket_evidence import call, address, SOCKET, CONNECT

SOURCE, HOST = process_fixture.SOURCE, process_fixture.HOST


class ChildFlowTests(unittest.TestCase):
    make_evidence = process_fixture.ProcessSocketMappingTests.make_evidence
    make_review = bridge_fixture.MappingReviewBridgeTests.make_review
    make_approval = bridge_fixture.MappingReviewBridgeTests.make_approval
    encode = staticmethod(bridge_fixture.flow_fixture.SocketFlowMappingTests.encode)
    make_preview = bridge_fixture.MappingReviewBridgeTests.make_preview

    def setUp(self):
        bridge_fixture.MappingReviewBridgeTests.setUp(self)
        parent = call(8, 59, exe="/usr/bin/dash", stamp="1795499998.123")
        def child(s):
            return s.replace("pid=123 ppid=12", "pid=124 ppid=123")
        rows = (parent, child(call(9, 59, stamp="1795499999.123")),
                child(SOCKET), child(CONNECT), address(11))
        self.data = ("\n".join(rows)+"\n").encode()
        self.process = self.make_evidence(self.data)
        for w in self.process["witnesses"]:
            if w["pid"] == 124:
                w["start_ticks"] = 101
        self.scope.update(audit_sha256=hashlib.sha256(self.data).hexdigest(),
                          process_evidence_sha256=_object_digest(self.process))
        p, c = self.process["witnesses"][:2]
        self.birth = dict(parent_exec_serial=8, child_exec_serial=9, boot_id=p["boot_id"],
                          pid_namespace=p["pid_namespace"], network_namespace=p["network_namespace"],
                          parent_pid=123, parent_start_ticks=100, child_pid=124, child_start_ticks=101,
                          observed_at=(datetime.fromisoformat(p["observed_at"].replace("Z", "+00:00"))
                                       + timedelta(milliseconds=500)).isoformat().replace("+00:00", "Z"),
                          monotonic_ns=p["monotonic_ns"]+500_000_000,
                          evidence_ref="synthetic-birth")
        self.lineage = dict(schema_version="1.0", run_id=self.scope["run_id"],
                            audit_sha256=self.scope["audit_sha256"],
                            process_evidence_sha256=_object_digest(self.process),
                            flow_evidence_sha256=_object_digest(self.scope), births=[self.birth])
        self.paths["auditd"].write_bytes(self.data)
        self.prepared = prepare_raw_exports(self.paths, self.ids, auditd_host=HOST)

    def compare(self, lineage=None):
        return compare_child_flow(self.data, self.flow_data, source_id=SOURCE, host=HOST,
                                  process_evidence=self.process, flow_evidence=self.scope,
                                  lineage_evidence=self.lineage if lineage is None else lineage)

    def preview_child(self):
        return prepare_mapping_review(self.paths, self.ids, auditd_host=HOST,
                                      prepared=self.prepared, process_evidence=self.process,
                                      flow_evidence=self.scope, identity=self.identity,
                                      endpoint=self.endpoint, lineage_evidence=self.lineage)

    def test_child_owned_flow_bound_to_parent_shell(self):
        before = copy.deepcopy(self.lineage)
        candidate, = self.compare()["candidates"]
        self.assertEqual((candidate["exec_serial"], candidate["connector_exec_serial"],
                          candidate["connect_serial"]), (8, 9, 11))
        self.assertFalse(self.compare()["process_lineage_verified"])
        preview = self.preview_child()
        self.assertEqual(preview["mapping_mode"], "direct_child")
        pair, = preview["pairs"]
        parent = next(e for e in self.prepared["events"] if e["source_type"] == "auditd"
                      and e["source_fields"]["audit_serial"] == 8)
        self.assertEqual(pair["host_event_id"], parent["event_id"])
        review = self.make_review(preview)
        report = analyze_mapping_reviewed_run(
            self.paths, self.ids, auditd_host=HOST, prepared=self.prepared,
            process_evidence=self.process, flow_evidence=self.scope, preview=preview,
            review=review, approval=self.make_approval(preview, review),
            lineage_evidence=self.lineage, detected_at=datetime(2026, 11, 26, tzinfo=timezone.utc))
        self.assertEqual(len(report["host_outbound_reasons"]), 1)
        self.assertEqual(report["workflow"]["report"]["status"], "no_complete_candidate")
        self.assertEqual(self.lineage, before)
        self.assertFalse(report["database_written"])

    def test_no_birth_no_child_candidate_and_legacy_unchanged(self):
        self.assertEqual(self.compare(dict(self.lineage, births=[]))["blockers"],
                         {"missing_creation_witness": 1})
        preview = self.make_preview()
        self.assertEqual(preview["pairs"], [])
        self.assertNotIn("mapping_mode", preview)

    def test_scope_and_snapshot_binding(self):
        for key, value in (("run_id", "other"), ("audit_sha256", "0"*64),
                           ("flow_evidence_sha256", "0"*64), ("process_evidence_sha256", "0"*64)):
            with self.assertRaises(ValueError):
                self.compare(dict(self.lineage, **{key: value}))

    def test_birth_identity_order_and_reference_rejected(self):
        for changes in ({"parent_pid": 999}, {"parent_start_ticks": 99},
                        {"child_start_ticks": 100}, {"pid_namespace": 999},
                        {"network_namespace": 999}, {"boot_id": "other"},
                        {"monotonic_ns": 1}, {"observed_at": "2026-01-01T00:00:00Z"},
                        {"evidence_ref": "tuple-ref"}, {"child_exec_serial": 11}):
            lineage = copy.deepcopy(self.lineage)
            lineage["births"][0].update(changes)
            with self.assertRaises(ValueError):
                self.compare(lineage)
        with self.assertRaises(ValueError):
            self.compare(dict(self.lineage, births=[self.birth, self.birth]))

    def test_competing_child_without_birth_blocks_candidate(self):
        row = call(12, 59, stamp="1795500001.123").replace("pid=123 ppid=12", "pid=125 ppid=123")
        self.data += (row+"\n").encode()
        self.process = self.make_evidence(self.data)
        for w in self.process["witnesses"]:
            if w["pid"] == 124:
                w["start_ticks"] = 101
        self.scope.update(audit_sha256=hashlib.sha256(self.data).hexdigest(),
                          process_evidence_sha256=_object_digest(self.process))
        self.lineage.update(audit_sha256=self.scope["audit_sha256"],
                            process_evidence_sha256=_object_digest(self.process),
                            flow_evidence_sha256=_object_digest(self.scope))
        self.assertEqual(self.compare()["blockers"], {"competing_parent_or_child": 1})

    def test_birth_clock_mismatch_with_valid_creation_order(self):
        lineage = copy.deepcopy(self.lineage)
        lineage["births"][0]["observed_at"] = self.process["witnesses"][0]["observed_at"]
        result = self.compare(lineage)
        self.assertEqual(result["candidates"], [])
        self.assertEqual(result["blockers"], {"clock_elapsed_mismatch": 1})

    def test_changed_birth_after_review_rejected(self):
        preview = self.preview_child()
        review = self.make_review(preview)
        self.lineage["births"][0]["evidence_ref"] = "changed-birth"
        with self.assertRaises(ValueError):
            analyze_mapping_reviewed_run(
                self.paths, self.ids, auditd_host=HOST, prepared=self.prepared,
                process_evidence=self.process, flow_evidence=self.scope, preview=preview,
                review=review, approval=self.make_approval(preview, review),
                lineage_evidence=self.lineage)


if __name__ == "__main__":
    unittest.main()
