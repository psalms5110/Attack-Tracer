"""Private CLI regression with synthetic witnesses; no real DB or kernel."""
import contextlib
import io
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

from detection_engine.mapping_workflow_cli import main
from detection_engine.scenario_b_lab_intake import DIRECTORIES, FILENAMES
from detection_engine.scenario_b_replay import _digest
from detection_engine.socket_flow_mapping import _object_digest
from detection_engine.web_host import event_fingerprint
import test_mapping_persistence_workflow as fixture

MODULE = "detection_engine.mapping_workflow_cli"


@unittest.skipUnless(os.name == "posix", "private POSIX workspace required")
class MappingWorkflowCLITests(unittest.TestCase):
    make_evidence = fixture.MappingPersistenceTests.make_evidence
    encode = staticmethod(fixture.MappingPersistenceTests.encode)
    make_preview = fixture.MappingPersistenceTests.make_preview
    make_review = fixture.MappingPersistenceTests.make_review
    make_approval = fixture.MappingPersistenceTests.make_approval
    preview_child = fixture.MappingPersistenceTests.preview_child

    def setUp(self):
        self.setup_workspace()

    def setup_workspace(self, child=False, source_prefix=None):
        fixture.complete_fixture(self, child=child)
        # Test-only namespace for appending independent synthetic fixtures to
        # an already populated CI database. Never rewrite actual evidence.
        if source_prefix is not None:
            self.ids = {s: source_prefix + "-" + s for s in self.ids}
            self.identity = dict(self.identity, source_id=self.ids["auditd"])
            self.endpoint = dict(self.endpoint, source_id=self.ids["suricata"])
            self.process.update(source_id=self.ids["auditd"], run_id=source_prefix)
            self.scope.update(audit_source_id=self.ids["auditd"],
                              flow_source_id=self.ids["suricata"], run_id=source_prefix,
                              process_evidence_sha256=_object_digest(self.process))
            if child:
                self.lineage.update(run_id=source_prefix,
                                    process_evidence_sha256=_object_digest(self.process),
                                    flow_evidence_sha256=_object_digest(self.scope))
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        for name in DIRECTORIES:
            (self.root / name).mkdir(mode=0o700)
        for source, path in self.paths.items():
            dst = self.root / "raw" / FILENAMES[source]
            dst.write_bytes(path.read_bytes())
            dst.chmod(0o600)
        self.write("reviewed/mapping-config.json",
                   dict(schema_version="1.0", source_ids=self.ids, auditd_host=fixture.HOST,
                        identity=self.identity, endpoint=self.endpoint,
                        mapping_mode="direct_child" if child else "same_process"))
        self.write("reviewed/process-evidence.json", self.process)
        self.write("reviewed/flow-evidence.json", self.scope)
        if child:
            self.write("reviewed/lineage-evidence.json", self.lineage)
        self.db = ["--database-url-env", "TEST_MAPPING_DB", "--expected-database", "mapping_test"]
        self.assertEqual(self.invoke("prepare")[0], 0)
        self.assertEqual(self.invoke("preview")[0], 0)
        self.prepared = self.read("normalized/prepared.json")
        self.preview = self.read("reports/mapping-preview.json")
        review = self.make_review(self.preview)
        pair, = self.preview["pairs"]
        web = next(e for e in self.prepared["events"] if e["source_type"] == "suricata"
                   and e["event_action"] == "http_request")
        review["web_host_links"] = [dict(run_id=self.preview["run_id"],
             web_event_id=web["event_id"], host_event_id=pair["host_event_id"],
             review_ref="synthetic-web-host", web_event_sha256=event_fingerprint(web),
             host_event_sha256=pair["host_event_sha256"], request_process_mapping_checked=True)]
        self.write("reviewed/review.json", review)
        self.write("reviewed/approval.json", self.make_approval(self.preview, review))

    def write(self, name, value):
        path = self.root / name
        path.write_text(json.dumps(value), encoding="utf-8")
        path.chmod(0o600)

    def read(self, name):
        return json.loads((self.root / name).read_text())

    def invoke(self, mode, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = main([mode, "--run-dir", str(self.root), *args])
        for private in (str(self.root), fixture.HOST, "synthetic-audit", "sha256"):
            self.assertNotIn(private, out.getvalue()+err.getvalue())
        return rc, json.loads(out.getvalue()) if out.getvalue() else None, err.getvalue()

    def analyze(self):
        return self.invoke("analyze", "--detected-at", "2026-11-26T00:00:00Z")

    def test_offline_chain_replay_plan_private_no_overwrite(self):
        with patch(MODULE+".create_engine") as engine:
            self.assertEqual(self.analyze()[0], 0)
            self.assertTrue(self.invoke("replay")[1]["mapping_result_replayed"])
            self.assertEqual(self.invoke("plan")[1]["status"], "ready_for_explicit_insert")
            engine.assert_not_called()
        for name in ("normalized/prepared.json", "reports/mapping-preview.json", "reports/mapping-result.json"):
            path = self.root / name
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            before = path.read_bytes()
            self.assertEqual(self.invoke({"prepared.json":"prepare","mapping-preview.json":"preview",
                                          "mapping-result.json":"analyze"}[path.name])[0], 2)
            self.assertEqual(path.read_bytes(), before)

    def test_partial_analysis_and_replay_not_storage(self):
        review = self.read("reviewed/review.json")
        review["web_host_links"] = []
        self.write("reviewed/review.json", review)
        self.write("reviewed/approval.json", self.make_approval(self.preview, review))
        self.assertEqual(self.analyze()[0], 5)
        self.assertEqual(self.invoke("replay")[0], 5)
        self.assertEqual(self.invoke("plan")[0], 2)
        self.assertEqual(self.read("reports/mapping-result.json")["workflow"]["report"]["status"],
                         "no_complete_candidate")

    def test_bad_review_or_approval_and_private_paths(self):
        approval = self.root / "reviewed/approval.json"
        approval.chmod(0o644)
        self.assertEqual(self.analyze()[0], 2)
        approval.chmod(0o600)
        target = approval.with_suffix(".bak")
        approval.rename(target)
        approval.symlink_to(target)
        self.assertEqual(self.analyze()[0], 2)
        approval.unlink()
        target.rename(approval)
        approval.write_text('{"schema_version":"1.0","schema_version":"1.0"}')
        self.assertEqual(self.analyze()[0], 2)
        self.assertFalse((self.root/"reports/mapping-result.json").exists())

    def test_bad_wrapper_or_raw_prevents_engine_creation(self):
        self.assertEqual(self.analyze()[0], 0)
        path = self.root/"reports/mapping-result.json"
        before = path.read_bytes()
        result = self.read("reports/mapping-result.json")
        result["approval_sha256"] = "0"*64
        self.write("reports/mapping-result.json", result)
        with patch(MODULE+".create_engine") as engine:
            self.assertEqual(self.invoke("replay")[0], 2)
            self.assertEqual(self.invoke("insert", *self.db, "--confirm-insert")[0], 2)
            path.write_bytes(before)
            with (self.root/"raw/nginx.log").open("ab") as stream:
                stream.write(b"\n")
            self.assertEqual(self.invoke("verify", *self.db)[0], 2)
            engine.assert_not_called()

    def test_explicit_db_modes_and_failure_boundaries(self):
        self.assertEqual(self.analyze()[0], 0)
        with patch.dict(os.environ, {"TEST_MAPPING_DB":"postgresql+psycopg://test:fixture@127.0.0.1:5432/mapping_test"}), \
                patch(MODULE+".create_engine") as factory, patch(MODULE+"._check_database"), \
                patch(MODULE+".insert_mapping_storage", return_value={"database_written":True}) as insert, \
                patch(MODULE+".verify_mapping_storage", return_value={"database_written":False}) as verify:
            for mode, args in (("insert", self.db), ("verify", self.db+["--confirm-insert"]), ("plan", self.db)):
                self.assertEqual(self.invoke(mode, *args)[0], 2)
            factory.assert_not_called()
            self.assertEqual(self.invoke("verify", *self.db)[0], 0)
            insert.assert_not_called()
            self.assertEqual(self.invoke("insert", *self.db, "--confirm-insert")[1]["status"],
                             "committed_and_readback_verified")
            verify.side_effect = ValueError("PRIVATE")
            self.assertEqual(self.invoke("insert", *self.db, "--confirm-insert")[0], 3)
            verify.reset_mock()
            insert.side_effect = ValueError("PRIVATE")
            self.assertEqual(self.invoke("insert", *self.db, "--confirm-insert")[0], 4)
            verify.assert_not_called()
            self.assertEqual(insert.call_count, 3)
            self.assertEqual(factory.return_value.dispose.call_count, 4)

    def test_direct_child_required_and_mode_not_silently_downgraded(self):
        self.setup_workspace(child=True)
        self.assertEqual(self.analyze()[0], 0)
        self.assertEqual(self.invoke("replay")[0], 0)
        (self.root/"reviewed/lineage-evidence.json").unlink()
        self.assertEqual(self.invoke("plan")[0], 2)

    def test_git_public_workspace_and_wrong_timestamp_mode(self):
        self.assertEqual(self.invoke("preview", "--detected-at", "2026-11-26T00:00:00Z")[0], 2)
        (self.root/".git").mkdir()
        self.assertEqual(self.invoke("preview")[0], 2)
        (self.root/".git").rmdir()
        self.root.chmod(0o755)
        self.assertEqual(self.invoke("preview")[0], 2)


if __name__ == "__main__":
    unittest.main()
