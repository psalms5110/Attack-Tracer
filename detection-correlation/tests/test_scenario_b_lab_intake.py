"""Local synthetic intake checks; not a real Lab capture."""
import contextlib
import io
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from detection_engine.scenario_b_lab_intake import DIRECTORIES, FILENAMES, inspect_intake, main
from test_scenario_b_raw_workflow import ScenarioBRawWorkflowTests


@unittest.skipUnless(os.name == "posix", "POSIX private mode checks")
class LabIntakeTests(unittest.TestCase):
    def setUp(self):
        fixture = ScenarioBRawWorkflowTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.root, self.ids, self.host = fixture.root.resolve(), fixture.ids, fixture.host
        for name in DIRECTORIES:
            (self.root / name).mkdir(mode=0o700)
        self.files = {}
        for source, old in fixture.paths.items():
            path = self.root / "raw" / FILENAMES[source]
            old.rename(path)
            path.chmod(0o600)
            self.files[source] = path
        self.options = dict(auditd_host=self.host, start="2026-10-14T00:00:00Z",
                            end="2026-10-15T00:00:00Z")

    def inspect(self, **changes):
        return inspect_intake(self.root, self.ids, **dict(self.options, **changes))

    def test_ready_only_for_review_no_writes(self):
        before = {p: p.read_bytes() for p in self.files.values()}
        result = self.inspect()
        self.assertEqual(result["status"], "ready_for_independent_review")
        self.assertEqual(sum(c["normalized"] for c in result["source_counts"].values()), 8)
        self.assertEqual(result["source_counts"]["auditd"]["outside_projection"], 1)
        self.assertEqual(result["observation_shape_counts"],
                         dict(nginx_http=1, suricata_http=1, suricata_flow=5, auditd_process_exec=1))
        self.assertFalse(result["capture_completeness_verified"])
        self.assertFalse(result["clock_alignment_verified"])
        self.assertFalse(result["ground_truth_verified"])
        self.assertFalse(result["database_written"])
        self.assertEqual(before, {p: p.read_bytes() for p in self.files.values()})
        self.assertFalse(list((self.root / "reports").iterdir()))
        self.assertNotIn(str(self.root), json.dumps(result))
        self.assertNotIn(self.host, json.dumps(result))
        self.assertNotIn("sha256", json.dumps(result))

    def test_missing_or_public_file_and_directory(self):
        self.files["nginx"].chmod(0o644)
        self.files["auditd"].unlink()
        (self.root / "labels").chmod(0o755)
        result = self.inspect()
        self.assertEqual(result["status"], "needs_attention")
        self.assertIsNone(result["source_counts"])
        self.assertIn({"check": "private_regular_export_required", "source": "nginx"}, result["blockers"])
        self.assertIn({"check": "private_regular_export_required", "source": "auditd"}, result["blockers"])
        self.assertIn({"check": "private_directory_required", "directory": "labels"}, result["blockers"])

    def test_symlink_and_git_workspace(self):
        path = self.files["nginx"]
        target = path.with_suffix(".bak")
        path.rename(target)
        path.symlink_to(target)
        self.assertEqual(self.inspect()["status"], "needs_attention")
        (self.root / ".git").mkdir()
        with self.assertRaises(ValueError):
            self.inspect()

    def test_hard_link_export_blocks_before_ingestion(self):
        path = self.files["nginx"]
        alias = self.root / "nginx-alias.log"
        os.link(path, alias)
        with patch("detection_engine.scenario_b_lab_intake.prepare_raw_exports") as prepare:
            result = self.inspect()
        prepare.assert_not_called()
        self.assertEqual(result["status"], "needs_attention")
        self.assertIsNone(result["source_counts"])
        self.assertIsNone(result["observation_shape_counts"])
        self.assertIn({"check": "private_regular_export_required", "source": "nginx"},
                      result["blockers"])

    def test_symlink_directory_and_noncanonical_root_block_before_ingestion(self):
        labels = self.root / "labels"
        target = self.root / "labels-original"
        labels.rename(target)
        labels.symlink_to(target, target_is_directory=True)
        with patch("detection_engine.scenario_b_lab_intake.prepare_raw_exports") as prepare:
            result = self.inspect()
            alias = self.root / "workspace-alias"
            alias.symlink_to(self.root, target_is_directory=True)
            with self.assertRaises(ValueError):
                inspect_intake(alias, self.ids, **self.options)
        prepare.assert_not_called()
        self.assertEqual(result["status"], "needs_attention")
        self.assertIn({"check": "private_directory_required", "directory": "labels"},
                      result["blockers"])

    def test_git_ancestor_and_invalid_source_config_block_before_ingestion(self):
        with patch("detection_engine.scenario_b_lab_intake.prepare_raw_exports") as prepare:
            duplicates = dict(self.ids, nginx=self.ids["auditd"])
            for bad_ids in (duplicates, dict(self.ids, nginx=" "), {"nginx": self.ids["nginx"]}):
                with self.subTest(source_count=len(bad_ids)), self.assertRaises(ValueError):
                    inspect_intake(self.root, bad_ids, **self.options)
            with self.assertRaises(ValueError):
                self.inspect(start="2026-10-14T00:00:00+00:00")
            nested = self.root / "nested-workspace"
            nested.mkdir(mode=0o700)
            (self.root / ".git").mkdir()
            with self.assertRaises(ValueError):
                inspect_intake(nested, self.ids, **self.options)
        prepare.assert_not_called()

    def test_invalid_utf8_or_nul_source_config_blocks_before_ingestion(self):
        with patch("detection_engine.scenario_b_lab_intake.prepare_raw_exports") as prepare:
            for bad in ("bad\x00source", "\ud800", "\udfff"):
                with self.subTest(value=repr(bad)):
                    with self.assertRaises(ValueError):
                        inspect_intake(self.root, dict(self.ids, nginx=bad), **self.options)
                    with self.assertRaises(ValueError):
                        self.inspect(auditd_host=bad)
        prepare.assert_not_called()

    def test_owner_read_only_exports_accepted_without_modification(self):
        for path in self.files.values():
            path.chmod(0o400)
        before = {p: (p.read_bytes(), p.stat().st_mode) for p in self.files.values()}
        result = self.inspect()
        self.assertEqual(result["status"], "ready_for_independent_review")
        self.assertEqual(before, {p: (p.read_bytes(), p.stat().st_mode) for p in self.files.values()})
        self.assertFalse(result["ground_truth_verified"])
        self.assertFalse(result["database_written"])

    def test_window_and_invalid_scope(self):
        result = self.inspect(start="2026-10-14T12:49:25Z")
        self.assertEqual(result["status"], "needs_attention")
        self.assertGreater(result["source_counts"]["suricata"]["outside_declared_utc_window"], 0)
        with self.assertRaises(ValueError):
            self.inspect(start="2026-10-16T00:00:00Z")
        with self.assertRaises(ValueError):
            self.inspect(start="2026-10-14T00:00:00")

    def set_flow_interval(self, start, end, report):
        rows = [json.loads(line) for line in self.files["suricata"].read_text().splitlines()]
        rows[-1].update(timestamp=report, flow={"start": start, "end": end})
        self.files["suricata"].write_text("".join(json.dumps(row) + "\n" for row in rows))

    def test_delayed_flow_requires_explicit_capture_end(self):
        self.set_flow_interval("2026-10-14T12:49:30.293091+0000",
                               "2026-10-14T12:49:30.313763+0000",
                               "2026-10-14T12:50:36.113798+0000")
        end = "2026-10-14T12:49:31Z"
        blocked = self.inspect(end=end)
        self.assertEqual(blocked["status"], "needs_attention")
        self.assertEqual(blocked["source_counts"]["suricata"]["outside_declared_utc_window"], 0)
        self.assertEqual(blocked["source_counts"]["suricata"]["outside_report_capture_window"], 1)
        ready = self.inspect(end=end, capture_end="2026-10-14T12:50:36.113798Z")
        self.assertEqual(ready["schema_version"], "1.1")
        self.assertEqual(ready["status"], "ready_for_independent_review")
        counts = ready["source_counts"]["suricata"]
        self.assertEqual(counts["flow_interval_checked"], 1)
        self.assertEqual(counts["flow_report_only"], 4)
        self.assertEqual(counts["delayed_flow_reports_within_capture"], 1)

    def test_capture_grace_does_not_extend_run_membership(self):
        self.set_flow_interval("2026-10-14T12:49:30Z",
                               "2026-10-14T12:49:32Z",
                               "2026-10-14T12:50:36Z")
        opts = dict(end="2026-10-14T12:49:31Z", capture_end="2026-10-14T12:51:00Z")
        report = self.inspect(**opts)
        self.assertEqual(report["source_counts"]["suricata"]["outside_declared_utc_window"], 1)
        self.assertEqual(report["source_counts"]["suricata"]["delayed_flow_reports_within_capture"], 0)
        self.assertEqual(report["status"], "needs_attention")
        # Remove interval: an old report-only Flow cannot claim grace.
        rows = [json.loads(line) for line in self.files["suricata"].read_text().splitlines()]
        rows[-1].pop("flow")
        self.files["suricata"].write_text("".join(json.dumps(row) + "\n" for row in rows))
        report = self.inspect(**opts)
        self.assertEqual(report["source_counts"]["suricata"]["outside_declared_utc_window"], 1)
        self.assertEqual(report["source_counts"]["suricata"]["flow_report_only"], 5)
        self.assertEqual(report["status"], "needs_attention")

    def test_invalid_flow_interval_never_falls_back_to_report(self):
        for start, end, report in (
            ("2026-10-14T12:49:31Z", "2026-10-14T12:49:30Z", "2026-10-14T12:50:00Z"),
            ("2026-10-14T12:49:30Z", "2026-10-14T12:50:01Z", "2026-10-14T12:50:00Z"),
            ("2026-10-14T12:49:30", "2026-10-14T12:49:31Z", "2026-10-14T12:50:00Z"),
            ("2026-10-14T12:49:30Z", None, "2026-10-14T12:50:00Z"),
        ):
            self.set_flow_interval(start, end, report)
            result = self.inspect()
            self.assertEqual(result["status"], "needs_attention")
            self.assertEqual(result["source_counts"]["suricata"]["invalid_flow_interval"], 1)
            self.assertIn({"check": "invalid_flow_interval", "source": "suricata"}, result["blockers"])

    def test_invalid_capture_scope_and_nonflow_grace(self):
        with self.assertRaises(ValueError):
            self.inspect(capture_end="2026-10-14T12:00:00Z")
        rows = [json.loads(line) for line in self.files["suricata"].read_text().splitlines()]
        rows[-2]["timestamp"] = "2026-10-14T12:51:00Z"
        self.files["suricata"].write_text("".join(json.dumps(row) + "\n" for row in rows))
        result = self.inspect(end="2026-10-14T12:50:00Z", capture_end="2026-10-14T12:52:00Z")
        self.assertEqual(result["status"], "needs_attention")
        self.assertEqual(result["source_counts"]["suricata"]["outside_declared_utc_window"], 1)

    def test_ingestion_error_and_empty_projection_are_not_negative_evidence(self):
        with self.files["nginx"].open("a", encoding="utf-8") as out:
            out.write("PRIVATE-INVALID\n")
        self.files["auditd"].write_text("", encoding="utf-8")
        result = self.inspect()
        self.assertEqual(result["status"], "needs_attention")
        self.assertEqual(result["source_counts"]["nginx"]["errors"], 1)
        self.assertEqual(result["source_counts"]["auditd"]["normalized"], 0)
        self.assertNotIn("PRIVATE-INVALID", json.dumps(result))
        self.assertIn({"check": "no_observation_of_expected_shape", "shape": "auditd_process_exec"},
                      result["blockers"])

    def test_cli_exit_codes_and_no_private_details(self):
        args = ["--run-dir", str(self.root), "--auditd-host", self.host,
                "--start", self.options["start"], "--end", self.options["end"]]
        for source, sid in self.ids.items():
            args += ["--" + source + "-source-id", sid]
        def call():
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = main(args)
            self.assertNotIn(str(self.root), out.getvalue() + err.getvalue())
            self.assertNotIn(self.host, out.getvalue() + err.getvalue())
            return rc
        self.assertEqual(call(), 0)
        self.files["nginx"].unlink()
        self.assertEqual(call(), 3)
        self.root.chmod(0o755)
        self.assertEqual(call(), 2)


if __name__ == "__main__":
    unittest.main()
