"""Synthetic three-source RAW -> review -> workflow integration; no live Lab."""
import contextlib
import copy
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

from detection_engine.scenario_b_raw_workflow import prepare_raw_exports, analyze_raw_exports, main
from detection_engine.scenario_b_workflow import build_run_package
from detection_engine.web_host import event_fingerprint
from test_raw_log_to_incident import SYNTHETIC_NGINX, SYNTHETIC_SURICATA, STAMP
from test_auditd_ingestion import RAW


class ScenarioBRawWorkflowTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.paths = {s: self.root / (s + ".log") for s in ("nginx", "suricata", "auditd")}
        self.ids = {s: "synthetic-" + s for s in self.paths}
        self.host = "synthetic-host"
        self.paths["nginx"].write_text(SYNTHETIC_NGINX + "\n", encoding="utf-8")
        flows = [dict(timestamp=f"2026-10-14T12:48:{i:02d}+0000",
                      event_type="flow", flow_id=i + 1, src_ip="192.0.2.10", src_port=45000+i,
                      dest_ip="192.0.2.20", dest_port=port, proto="TCP")
                 for i, port in enumerate((22, 80, 443, 8080))]
        outbound = dict(timestamp="2026-10-14T12:49:30+0000", event_type="flow",
                        flow_id=100, src_ip="192.0.2.20", src_port=45444,
                        dest_ip="198.51.100.20", dest_port=443, proto="TCP")
        self.paths["suricata"].write_text("".join(json.dumps(e) + "\n" for e in
                                                  flows + [SYNTHETIC_SURICATA, outbound]), encoding="utf-8")
        epoch = int(datetime(2026, 10, 14, 12, 49, 20, tzinfo=timezone.utc).timestamp())
        self.paths["auditd"].write_text(RAW.replace("1795500000", str(epoch)) + "\n" +
            f'type=EXECVE msg=audit({epoch}.123:42): argc=1 a0="PRIVATE-ARG"\n', encoding="utf-8")

    def prepare(self):
        return prepare_raw_exports(self.paths, self.ids, auditd_host=self.host)

    def review(self, prepared):
        # Fabricated assertions ONLY for synthetic tests, never produced by the bridge.
        events = prepared["events"]
        w = next(e for e in events if e["source_type"] == "suricata" and e["event_action"] == "http_request")
        h = next(e for e in events if e["source_type"] == "auditd")
        f = next(e for e in events if e["dst_ip"] == "198.51.100.20")
        run = "synthetic-run"
        return {
            "verified_run": dict(schema_version="0.1.0", run_id=run, verification_ref="PRIVATE-RUN",
                                 event_ids=[e["event_id"] for e in events],
                                 identity_mapping_checked=True, clock_alignment_checked=True),
            "identity": dict(source_id=self.ids["auditd"], host=self.host, euid=1234),
            "endpoint": dict(source_id=self.ids["suricata"], internal_ip="192.0.2.20",
                             external_ip="198.51.100.20", protocol="TCP", destination_port=443),
            "web_host_links": [dict(run_id=run, web_event_id=w["event_id"], host_event_id=h["event_id"],
                                    review_ref="PRIVATE-WH", web_event_sha256=event_fingerprint(w),
                                    host_event_sha256=event_fingerprint(h), request_process_mapping_checked=True)],
            "host_outbound_links": [dict(run_id=run, host_event_id=h["event_id"], outbound_event_id=f["event_id"],
                                         review_ref="PRIVATE-HO", host_event_sha256=event_fingerprint(h),
                                         outbound_event_sha256=event_fingerprint(f),
                                         process_socket_mapping_checked=True, socket_flow_mapping_checked=True)],
        }

    def analyze(self, prepared, review):
        return analyze_raw_exports(self.paths, self.ids, auditd_host=self.host,
                                   prepared=prepared, review=review, detected_at=STAMP)

    def test_three_source_full_candidate_and_exact_workflow(self):
        prepared = self.prepare()
        self.assertEqual(prepared["status"], "review_required")
        self.assertEqual(len(prepared["events"]), 8)
        self.assertEqual(prepared["source_counts"]["auditd"]["outside_projection"], 1)
        self.assertFalse(prepared["capture_completeness_verified"])
        self.assertNotIn("verified_run", prepared)
        review = self.review(prepared)
        before = copy.deepcopy((prepared, review))
        result = self.analyze(prepared, review)
        self.assertEqual(result, build_run_package(prepared["events"], review, detected_at=STAMP))
        self.assertEqual(result["report"]["status"], "candidate_preview")
        self.assertEqual(result["report"]["detection_counts"],
                         {"DET-001": 1, "DET-002": 2, "DET-003": 1, "DET-004": 1})
        self.assertEqual(len(result["report"]["canonical_preview"]["incident"]["event_ids"]), 7)
        self.assertEqual((prepared, review), before)

    def test_delayed_outbound_report_keeps_reviewed_full_candidate(self):
        rows = [json.loads(line) for line in self.paths["suricata"].read_text().splitlines()]
        rows[-1].update(timestamp="2026-10-14T12:50:36.113798+0000",
                        flow={"start": "2026-10-14T12:49:30.293091+0000",
                              "end": "2026-10-14T12:49:30.313763+0000"})
        self.paths["suricata"].write_text("".join(json.dumps(e) + "\n" for e in rows))
        prepared = self.prepare()
        self.assertEqual(prepared["status"], "review_required")
        flow = next(e for e in prepared["events"] if e["dst_ip"] == "198.51.100.20")
        self.assertEqual(flow["timestamp"], "2026-10-14T12:50:36.113798Z")
        result = self.analyze(prepared, self.review(prepared))
        self.assertEqual(result["report"]["status"], "candidate_preview")
        self.assertEqual(result["report"]["detection_counts"],
                         {"DET-001": 1, "DET-002": 2, "DET-003": 1, "DET-004": 1})

    def test_enriched_audit_projection_and_private_snapshot(self):
        original = self.prepare()
        review = self.review(original)
        rows = self.paths["auditd"].read_text().split("\n")
        rows[0] += '\x1dARCH=x86_64 SYSCALL=execve EUID="PRIVATE-TRANSLATION"'
        self.paths["auditd"].write_text("\n".join(rows), encoding="utf-8")
        enriched = self.prepare()
        self.assertEqual(enriched["status"], "review_required")
        self.assertEqual(enriched["events"], original["events"])
        self.assertEqual(enriched["source_counts"], original["source_counts"])
        self.assertEqual(enriched["events_sha256"], original["events_sha256"])
        self.assertNotEqual(enriched["raw_sha256"]["auditd"], original["raw_sha256"]["auditd"])
        self.assertNotIn("PRIVATE-TRANSLATION", json.dumps(enriched))
        with self.assertRaises(ValueError):
            self.analyze(original, review)
        self.assertEqual(self.analyze(enriched, self.review(enriched))["report"]["status"],
                         "candidate_preview")

    def test_raw_byte_change_even_without_event_change_rejected(self):
        prepared = self.prepare()
        review = self.review(prepared)
        with self.paths["nginx"].open("a", encoding="utf-8") as stream:
            stream.write("\n")
        self.assertEqual(self.prepare()["events_sha256"], prepared["events_sha256"])
        with self.assertRaises(ValueError):
            self.analyze(prepared, review)

    def test_tampered_snapshot_and_review_scope_rejected(self):
        prepared = self.prepare()
        review = self.review(prepared)
        altered = copy.deepcopy(prepared)
        altered["events"][0]["timestamp"] = "2026-01-01T00:00:00Z"
        with self.assertRaises(ValueError):
            self.analyze(altered, review)
        for key in ("identity", "endpoint"):
            bad = copy.deepcopy(review)
            bad[key]["source_id"] = "outside"
            with self.assertRaises(ValueError):
                self.analyze(prepared, bad)
        bad = copy.deepcopy(review)
        bad["verified_run"]["event_ids"].pop()
        with self.assertRaises(ValueError):
            self.analyze(prepared, bad)

    def test_errors_block_analysis_but_keep_preparation_counts(self):
        with self.paths["nginx"].open("a", encoding="utf-8") as stream:
            stream.write("PRIVATE-INVALID\n")
        prepared = self.prepare()
        self.assertEqual(prepared["status"], "ingestion_errors")
        self.assertEqual(prepared["source_counts"]["nginx"]["errors"], 1)
        self.assertNotIn("PRIVATE-INVALID", json.dumps(prepared))
        with self.assertRaises(ValueError):
            self.analyze(prepared, self.review(prepared))

    def test_duplicate_source_id_or_same_file_rejected(self):
        with self.assertRaises(ValueError):
            prepare_raw_exports(self.paths, dict(self.ids, nginx=self.ids["auditd"]), auditd_host=self.host)
        with self.assertRaises(ValueError):
            prepare_raw_exports(dict(self.paths, nginx=self.paths["auditd"]), self.ids, auditd_host=self.host)

    def test_invalid_source_text_rejected_before_read(self):
        for bad in ("bad\x00source", "\ud800", " source "):
            with self.subTest(value=repr(bad)), patch(
                    "detection_engine.scenario_b_raw_workflow._file_digest") as digest:
                with self.assertRaises(ValueError):
                    prepare_raw_exports(self.paths, dict(self.ids, nginx=bad), auditd_host=self.host)
                with self.assertRaises(ValueError):
                    prepare_raw_exports(self.paths, self.ids, auditd_host=bad)
                digest.assert_not_called()

    def test_same_bytes_replacement_during_ingestion_rejected(self):
        from detection_engine import scenario_b_raw_workflow as workflow
        original = workflow.ingest_nginx_file
        def replace_after_read(path, **options):
            result = original(path, **options)
            replacement = path.with_suffix(".replacement")
            replacement.write_bytes(path.read_bytes())
            replacement.replace(path)
            return result
        with patch.object(workflow, "ingest_nginx_file", side_effect=replace_after_read):
            with self.assertRaisesRegex(ValueError, "raw export changed"):
                self.prepare()

    def test_missing_reviewed_link_stays_partial(self):
        prepared = self.prepare()
        review = self.review(prepared)
        review["host_outbound_links"] = []
        result = self.analyze(prepared, review)
        self.assertEqual(result["report"]["status"], "no_complete_candidate")
        self.assertIsNone(result["report"]["unpersisted_storage_handoff"])

    def test_cli_private_output_no_overwrite_and_no_analysis_on_errors(self):
        common = ["--auditd-host", self.host]
        for source in self.paths:
            common += ["--" + source, str(self.paths[source]),
                       "--" + source + "-source-id", self.ids[source]]
        prepared, review, output = (self.root / name for name in ("prepared.json", "review.json", "workflow.json"))
        args = ["prepare", *common, "--output", str(prepared)]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main(args), 0)
        self.assertEqual(stat.S_IMODE(prepared.stat().st_mode), 0o600)
        self.assertNotIn("sha256", out.getvalue())
        self.assertNotIn(str(self.root), out.getvalue())
        saved = prepared.read_bytes()
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(args), 2)
        self.assertEqual(prepared.read_bytes(), saved)
        review.write_text(json.dumps(self.review(json.loads(saved))), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["analyze", *common, "--prepared", str(prepared),
                                  "--review", str(review), "--output", str(output)]), 0)
        self.assertEqual(json.loads(output.read_text())["report"]["status"], "candidate_preview")
        self.assertEqual(stat.S_IMODE(output.stat().st_mode), 0o600)
        with self.paths["nginx"].open("a", encoding="utf-8") as stream:
            stream.write("PRIVATE-INVALID\n")
        failed = self.root / "failed-preparation.json"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["prepare", *common, "--output", str(failed)]), 3)
        self.assertEqual(json.loads(failed.read_text())["status"], "ingestion_errors")
        blocked = self.root / "blocked.json"
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["analyze", *common, "--prepared", str(failed),
                                   "--review", str(review), "--output", str(blocked)]), 2)
        self.assertFalse(blocked.exists())


if __name__ == "__main__":
    unittest.main()
