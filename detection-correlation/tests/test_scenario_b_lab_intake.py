"""Local synthetic intake checks; not a real Lab capture."""
import contextlib
import io
import json
import os
from pathlib import Path
import unittest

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

    def test_window_and_invalid_scope(self):
        result = self.inspect(start="2026-10-14T12:49:25Z")
        self.assertEqual(result["status"], "needs_attention")
        self.assertGreater(result["source_counts"]["suricata"]["outside_declared_utc_window"], 0)
        with self.assertRaises(ValueError):
            self.inspect(start="2026-10-16T00:00:00Z")
        with self.assertRaises(ValueError):
            self.inspect(start="2026-10-14T00:00:00")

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
