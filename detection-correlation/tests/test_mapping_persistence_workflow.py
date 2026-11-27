"""Synthetic complete mapping -> persistence boundary, no real kernel or DB."""
import copy
import hashlib
from datetime import datetime, timedelta, timezone
import unittest
from unittest.mock import Mock, patch

from detection_engine.mapping_persistence_workflow import (
    plan_mapping_storage, insert_mapping_storage, verify_mapping_storage,
)
from detection_engine.mapping_review_bridge import analyze_mapping_reviewed_run
from detection_engine.scenario_b_raw_workflow import prepare_raw_exports
from detection_engine.socket_flow_mapping import _object_digest
from detection_engine.web_host import event_fingerprint
import test_mapping_review_bridge as bridge_fixture
import test_child_flow_mapping as child_fixture
from test_raw_log_to_incident import SYNTHETIC_SURICATA

MODULE = "detection_engine.mapping_persistence_workflow"
HOST = bridge_fixture.HOST


def complete_fixture(sample, *, child=False):
    """Add synthetic recon and HTTP observations to existing mapping fixture."""
    if child:
        child_fixture.ChildFlowTests.setUp(sample)
    else:
        bridge_fixture.MappingReviewBridgeTests.setUp(sample)
    host_at = datetime.fromisoformat(sample.process["witnesses"][0]["observed_at"].replace("Z", "+00:00"))
    # Recon reports before web, web before host. All same reviewed Run.
    web_at = host_at - timedelta(seconds=5)
    src, dst = "192.0.2.10", "192.0.2.20"
    flows = []
    for i, port in enumerate((22, 80, 443, 8080)):
        at = (web_at - timedelta(seconds=10-i)).isoformat()
        flows.append(dict(timestamp=at, event_type="flow", flow_id=i+1,
                          in_iface=sample.scope["sensor_interface"], ip_v=4,
                          src_ip=src, src_port=45000+i, dest_ip=dst, dest_port=port,
                          proto="TCP", flow=dict(start=at, end=at)))
    http = dict(SYNTHETIC_SURICATA, timestamp=web_at.isoformat())
    sample.paths["suricata"].write_bytes(sample.encode(*flows, http, sample.row))
    sample.flow_data = sample.paths["suricata"].read_bytes()
    sample.scope["flow_sha256"] = hashlib.sha256(sample.flow_data).hexdigest()
    # Nginx observation stays a separate benign event; no optional HTTP pair.
    # Use fixed English month abbreviation, independent of process locale.
    months = ('Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec')
    nginx_at = f'{web_at.day:02d}/{months[web_at.month-1]}/{web_at.year}:{web_at:%H:%M:%S} +0000'
    sample.paths['nginx'].write_text(f'192.0.2.20 - - [{nginx_at}] "GET / HTTP/1.1" 302 0 "-" "test"\n')
    sample.prepared = prepare_raw_exports(sample.paths, sample.ids, auditd_host=HOST)
    if child:
        sample.lineage["flow_evidence_sha256"] = _object_digest(sample.scope)
        sample.preview = sample.preview_child()
    else:
        sample.preview = sample.make_preview()
    sample.review = sample.make_review(sample.preview)
    pair, = sample.preview["pairs"]
    web = next(e for e in sample.prepared["events"]
               if e["source_type"] == "suricata" and e["event_action"] == "http_request")
    sample.review["web_host_links"] = [dict(
        run_id=sample.preview["run_id"], web_event_id=web["event_id"],
        host_event_id=pair["host_event_id"], review_ref="synthetic-web-host",
        web_event_sha256=event_fingerprint(web), host_event_sha256=pair["host_event_sha256"],
        request_process_mapping_checked=True)]
    sample.approval = sample.make_approval(sample.preview, sample.review)
    sample.inputs = dict(auditd_host=HOST, prepared=sample.prepared,
                         process_evidence=sample.process, flow_evidence=sample.scope,
                         preview=sample.preview, review=sample.review, approval=sample.approval)
    if child:
        sample.inputs["lineage_evidence"] = sample.lineage
    sample.result = analyze_mapping_reviewed_run(
        sample.paths, sample.ids, **sample.inputs,
        detected_at=datetime(2026, 11, 26, tzinfo=timezone.utc))
    sample.inputs["mapping_result"] = sample.result


class MappingPersistenceTests(unittest.TestCase):
    make_evidence = bridge_fixture.MappingReviewBridgeTests.make_evidence
    encode = staticmethod(bridge_fixture.flow_fixture.SocketFlowMappingTests.encode)
    make_preview = bridge_fixture.MappingReviewBridgeTests.make_preview
    make_review = bridge_fixture.MappingReviewBridgeTests.make_review
    make_approval = bridge_fixture.MappingReviewBridgeTests.make_approval
    preview_child = child_fixture.ChildFlowTests.preview_child

    def setUp(self):
        complete_fixture(self)
        self.assertEqual(self.result["workflow"]["report"]["status"], "candidate_preview")
        self.assertEqual(self.preview["blockers"], {})

    def plan(self, **changes):
        return plan_mapping_storage(self.paths, self.ids, **dict(self.inputs, **changes))

    def call(self, method, engine=None, **changes):
        return method(engine, paths=self.paths, source_ids=self.ids,
                      **dict(self.inputs, **changes))

    def test_complete_plan_is_offline_and_aggregate(self):
        before = copy.deepcopy(self.inputs)
        report = self.plan()
        self.assertEqual(report["status"], "ready_for_explicit_insert")
        self.assertTrue(report["mapping_evidence_replayed"])
        self.assertFalse(report["mapping_evidence_persisted"])
        self.assertFalse(report["database_written"])
        self.assertFalse(report["external_review_authenticated"])
        self.assertEqual(self.inputs, before)
        self.assertNotIn("mapping_preview_sha256", report)

    def test_insert_and_readback_delegate_only_after_replay(self):
        engine = Mock()
        with patch(MODULE+".insert_workflow_storage", return_value={"database_written": True}) as insert, \
                patch(MODULE+".verify_workflow_storage", return_value={"database_written": False}) as verify:
            self.assertTrue(self.call(insert_mapping_storage, engine)["mapping_evidence_replayed"])
            self.assertTrue(self.call(verify_mapping_storage, engine)["mapping_evidence_replayed"])
            expected = dict(events=self.prepared["events"], review=self.review,
                            package=self.result["workflow"])
            insert.assert_called_once_with(engine, **expected)
            verify.assert_called_once_with(engine, **expected)

    def test_missing_or_altered_wrapper_rejects_before_db(self):
        for changed in (None, self.result["workflow"], dict(self.result, approval_sha256="0"*64),
                        dict(self.result, host_outbound_reasons=[]),
                        dict(self.result, database_written=True)):
            with patch(MODULE+".insert_workflow_storage") as insert, \
                    patch(MODULE+".verify_workflow_storage") as verify:
                for method in (insert_mapping_storage, verify_mapping_storage):
                    with self.assertRaises(ValueError):
                        self.call(method, Mock(), mapping_result=changed)
                insert.assert_not_called()
                verify.assert_not_called()

    def test_tampered_witness_approval_preview_or_review(self):
        for field, key, value in (("approval", "review_ref", "changed"),
                                  ("flow_evidence", "flow_sha256", "0"*64),
                                  ("process_evidence", "audit_sha256", "0"*64),
                                  ("preview", "pairs", []),
                                  ("review", "web_host_links", []),
                                  ("prepared", "events", [])):
            item = copy.deepcopy(self.inputs[field])
            item[key] = value
            with patch(MODULE+".insert_workflow_storage") as insert:
                with self.assertRaises(ValueError):
                    self.call(insert_mapping_storage, Mock(), **{field: item})
                insert.assert_not_called()

    def test_raw_change_blocks_both_db_paths(self):
        with self.paths["nginx"].open("ab") as stream:
            stream.write(b"\n")
        with patch(MODULE+".insert_workflow_storage") as insert, \
                patch(MODULE+".verify_workflow_storage") as verify:
            for method in (insert_mapping_storage, verify_mapping_storage):
                with self.assertRaises(ValueError):
                    self.call(method, Mock())
            insert.assert_not_called()
            verify.assert_not_called()

    def test_partial_replayed_wrapper_cannot_insert(self):
        review = dict(self.review, web_host_links=[])
        approval = self.make_approval(self.preview, review)
        inputs = dict(self.inputs, review=review, approval=approval)
        inputs.pop("mapping_result")
        partial = analyze_mapping_reviewed_run(
            self.paths, self.ids, **inputs,
            detected_at=datetime(2026, 11, 26, tzinfo=timezone.utc))
        self.assertEqual(partial["workflow"]["report"]["status"], "no_complete_candidate")
        with patch(MODULE+".insert_workflow_storage") as insert:
            with self.assertRaises(ValueError):
                self.call(insert_mapping_storage, Mock(), review=review, approval=approval,
                          mapping_result=partial)
            insert.assert_not_called()

    def test_direct_child_replay_and_required_lineage(self):
        complete_fixture(self, child=True)
        self.assertEqual(self.result["workflow"]["report"]["status"], "candidate_preview")
        self.assertTrue(self.plan()["mapping_evidence_replayed"])
        with patch(MODULE+".insert_workflow_storage") as insert:
            with self.assertRaises(ValueError):
                self.call(insert_mapping_storage, Mock(), lineage_evidence=None)
            insert.assert_not_called()
        changed = copy.deepcopy(self.lineage)
        changed["births"][0]["evidence_ref"] = "changed"
        with self.assertRaises(ValueError):
            self.plan(lineage_evidence=changed)


if __name__ == "__main__":
    unittest.main()
