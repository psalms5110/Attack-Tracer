"""Synthetic private mapping-to-workflow integration; not actual witnesses."""
import copy
import hashlib
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest

from detection_engine.mapping_review_bridge import prepare_mapping_review, analyze_mapping_reviewed_run
from detection_engine.scenario_b_raw_workflow import prepare_raw_exports
from detection_engine.scenario_b_replay import _digest
from detection_engine.web_host import event_fingerprint
from detection_engine.socket_flow_mapping import _object_digest
import test_socket_flow_mapping as flow_fixture
import test_process_socket_mapping as process_fixture

SOURCE, HOST = process_fixture.SOURCE, process_fixture.HOST


class MappingReviewBridgeTests(unittest.TestCase):
    def setUp(self):
        flow_fixture.SocketFlowMappingTests.setUp(self)
        # Fabricated shell executable performing its own socket calls; not a
        # claim that an ordinary shell or the old separate probes did so.
        self.data = self.data.replace(b"/usr/bin/curl", b"/usr/bin/dash")
        self.data = self.data.replace(b"1795500000.123:9", b"1795499999.123:9")
        self.process = self.make_evidence(self.data)
        self.scope.update(audit_sha256=hashlib.sha256(self.data).hexdigest(),
                          process_evidence_sha256=_object_digest(self.process))
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.paths = {k: root / (k+".log") for k in ("nginx", "suricata", "auditd")}
        self.paths["auditd"].write_bytes(self.data)
        self.paths["suricata"].write_bytes(self.flow_data)
        self.paths["nginx"].write_text(
            '192.0.2.20 - - [14/Oct/2026:12:49:30 +0000] "GET / HTTP/1.1" 302 0 "-" "test"\n')
        self.ids = dict(auditd=SOURCE, suricata=self.scope["flow_source_id"], nginx="synthetic-nginx")
        self.prepared = prepare_raw_exports(self.paths, self.ids, auditd_host=HOST)
        self.identity = dict(source_id=SOURCE, host=HOST, euid=1234)
        self.endpoint = dict(source_id=self.ids["suricata"], internal_ip=self.row["src_ip"],
                             external_ip=self.row["dest_ip"], protocol="TCP",
                             destination_port=self.row["dest_port"])
        self.preview = self.make_preview()
        self.review = self.make_review(self.preview)
        self.approval = self.make_approval(self.preview, self.review)

    make_evidence = process_fixture.ProcessSocketMappingTests.make_evidence
    encode = staticmethod(flow_fixture.SocketFlowMappingTests.encode)

    def make_preview(self, prepared=None, scope=None):
        return prepare_mapping_review(self.paths, self.ids, auditd_host=HOST,
                                      prepared=self.prepared if prepared is None else prepared,
                                      process_evidence=self.process,
                                      flow_evidence=self.scope if scope is None else scope,
                                      identity=self.identity, endpoint=self.endpoint)

    def make_review(self, preview):
        run = preview["run_id"]
        return {
            "verified_run": dict(schema_version="0.1.0", run_id=run,
                                 verification_ref="synthetic-manifest",
                                 event_ids=[e["event_id"] for e in self.prepared["events"]],
                                 identity_mapping_checked=True, clock_alignment_checked=True),
            "identity": self.identity, "endpoint": self.endpoint, "web_host_links": [],
            "host_outbound_links": [
                dict(run_id=run, host_event_id=p["host_event_id"],
                     outbound_event_id=p["outbound_event_id"], review_ref="synthetic-review",
                     host_event_sha256=p["host_event_sha256"], outbound_event_sha256=p["outbound_event_sha256"],
                     process_socket_mapping_checked=True, socket_flow_mapping_checked=True)
                for p in preview["pairs"]],
        }

    def make_approval(self, preview, review):
        # Synthetic assertions are supplied by tests, not the production bridge.
        return dict(schema_version="1.0", run_id=preview["run_id"], preview_sha256=_digest(preview),
                    review_sha256=_digest(review), review_ref="synthetic-independent-approval")

    def analyze(self, *, preview=None, review=None, approval=None, scope=None):
        return analyze_mapping_reviewed_run(
            self.paths, self.ids, auditd_host=HOST, prepared=self.prepared,
            process_evidence=self.process, flow_evidence=self.scope if scope is None else scope,
            preview=self.preview if preview is None else preview,
            review=self.review if review is None else review,
            approval=self.approval if approval is None else approval,
            detected_at=datetime(2026, 11, 26, tzinfo=timezone.utc))

    def test_same_process_to_existing_gate_and_partial_workflow(self):
        pair, = self.preview["pairs"]
        self.assertFalse(self.preview["review_created"])
        self.assertNotIn("process_socket_mapping_checked", pair)
        before = copy.deepcopy((self.preview, self.review, self.approval))
        report = self.analyze()
        reason, = report["host_outbound_reasons"]
        self.assertEqual(reason["event_ids"], [pair["host_event_id"], pair["outbound_event_id"]])
        self.assertEqual(reason["matching_criteria"]["time_basis"], "suricata_flow_start")
        self.assertEqual(report["workflow"]["diagnostics"]["stage_candidate_counts"]["CORR-HOST-OUTBOUND"], 1)
        self.assertEqual(report["workflow"]["report"]["status"], "no_complete_candidate")
        self.assertIsNone(report["workflow"]["report"]["canonical_preview"])
        self.assertFalse(report["database_written"])
        self.assertEqual(before, (self.preview, self.review, self.approval))

    def test_missing_approval_or_review_flags_rejected(self):
        with self.assertRaises(ValueError):
            self.analyze(approval={})
        review = copy.deepcopy(self.review)
        review["host_outbound_links"][0]["process_socket_mapping_checked"] = False
        with self.assertRaises(ValueError):
            self.analyze(review=review, approval=self.make_approval(self.preview, review))

    def test_review_cannot_drop_or_replace_mapped_pair(self):
        for mode in ("omit", "replace"):
            review = copy.deepcopy(self.review)
            if mode == "omit":
                review["host_outbound_links"] = []
            else:
                nginx = next(e for e in self.prepared["events"] if e["source_type"] == "nginx")
                review["host_outbound_links"][0].update(
                    host_event_id=nginx["event_id"], host_event_sha256=event_fingerprint(nginx))
            with self.assertRaises(ValueError):
                self.analyze(review=review, approval=self.make_approval(self.preview, review))

    def test_tamper_preview_or_review_snapshot(self):
        preview = copy.deepcopy(self.preview)
        preview["pairs"][0]["mapping"]["flow_id"] += 1
        with self.assertRaises(ValueError):
            self.analyze(preview=preview, approval=self.make_approval(preview, self.review))
        review = copy.deepcopy(self.review)
        review["verified_run"]["verification_ref"] = "changed"
        with self.assertRaises(ValueError):
            self.analyze(review=review)

    def test_original_change_and_run_membership(self):
        review = copy.deepcopy(self.review)
        review["verified_run"]["event_ids"].pop()
        with self.assertRaises(ValueError):
            self.analyze(review=review, approval=self.make_approval(self.preview, review))
        with self.paths["nginx"].open("ab") as f:
            f.write(b"\n")
        with self.assertRaises(ValueError):
            self.analyze()

    def test_missing_mapping_and_stage_rule_mismatch(self):
        scope = dict(self.scope, mappings=[])
        preview = self.make_preview(scope=scope)
        self.assertEqual(preview["pairs"], [])
        self.assertEqual(preview["blockers"]["incomplete_connect_tuple_coverage"], 1)
        review = self.make_review(preview)
        report = self.analyze(preview=preview, review=review,
                              approval=self.make_approval(preview, review), scope=scope)
        self.assertEqual(report["host_outbound_reasons"], [])
        self.identity = dict(self.identity, euid=2345)
        preview = self.make_preview()
        self.assertEqual(preview["pairs"], [])
        self.assertEqual(preview["blockers"]["stage_rule_not_matched"], 1)


if __name__ == "__main__":
    unittest.main()
