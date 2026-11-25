"""Synthetic-only regression checks for offline report and exclusion policy."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from detection_engine.evaluation_report import build_report


def evaluated(target, case_id, actual, predicted):
    return dict(target=target, case_id=case_id, status="evaluated",
                actual_positive=actual, predicted_positive=predicted)


def excluded(target, case_id, reason):
    return dict(target=target, case_id=case_id, status="excluded", reason=reason)


def dataset(*cases):
    return dict(schema_version="1.0", dataset_kind="synthetic", cases=list(cases))


class EvaluationReportTests(unittest.TestCase):
    def test_targets_are_separate_and_exclusions_are_not_negatives(self):
        source = dataset(
            evaluated("DET-001", "shared", True, True),
            evaluated("DET-001", "fp", False, True),
            evaluated("DET-002", "shared", True, False),
            excluded("DET-002", "unknown", "ground_truth_unverified"),
            excluded("CORR-RECON-WEB", "missing", "missing_evidence"),
        )
        report = build_report(source)
        self.assertEqual((report["total_cases"], report["evaluated_cases"], report["excluded_cases"]), (5, 3, 2))
        a, b, c = (report["targets"][target] for target in ("DET-001", "DET-002", "CORR-RECON-WEB"))
        self.assertEqual(a["metrics"]["precision"], 0.5)
        self.assertEqual(b["metrics"]["false_negative"], 1)
        self.assertEqual(b["metrics"]["true_negative"], 0)
        self.assertEqual(b["exclusion_reasons"]["ground_truth_unverified"], 1)
        self.assertIsNone(c["metrics"])

    def test_empty_target_and_all_excluded_do_not_inflate_scores(self):
        report = build_report(dataset(excluded("DET-001", "x", "execution_failed")))
        self.assertEqual(report["evaluated_cases"], 0)
        self.assertIsNone(report["targets"]["DET-001"]["metrics"])
        self.assertEqual(report["targets"]["DET-002"]["total_cases"], 0)
        self.assertIsNone(report["targets"]["DET-002"]["metrics"])

    def test_labelled_input_not_mutated_or_reported(self):
        source = dataset(evaluated("DET-001", "PRIVATE-CASE-ID", True, True))
        source["dataset_kind"] = "lab_reviewed"
        before = copy.deepcopy(source)
        report = build_report(source)
        self.assertEqual(source, before)
        self.assertFalse(report["provenance_verified_by_tool"])
        self.assertNotIn("PRIVATE-CASE-ID", json.dumps(report))

    def test_strict_contract_rejects_bad_rows(self):
        good = evaluated("DET-001", "x", True, True)
        invalid = [
            dataset(), dataset(good, good),
            dataset({**good, "target": "unknown"}),
            dataset({**good, "predicted_positive": 1}),
            dataset({**good, "actual_positive": None}),
            dataset({**good, "raw_event": "PRIVATE-RAW"}),
            dataset({**excluded("DET-001", "x", "missing_evidence"), "predicted_positive": False}),
            dataset(excluded("DET-002", "x", "PRIVATE-REASON")),
            dataset({**good, "status": "pending"}),
            dataset({**good, "case_id": " "}),
            {**dataset(good), "dataset_kind": "unknown"},
            {**dataset(good), "schema_version": "2.0"},
        ]
        for bad in invalid:
            with self.subTest(index=invalid.index(bad)):
                with self.assertRaises(ValueError) as error:
                    build_report(bad)
                self.assertNotIn("PRIVATE-", str(error.exception))

    def invoke(self, raw, path=None):
        return subprocess.run(
            [sys.executable, "-m", "detection_engine.evaluation_report", path or "-"],
            cwd=ROOT, input=raw, capture_output=True, timeout=15,
            env={**os.environ, "PYTHONPATH": str(ROOT)},
        )

    def test_cli_stdin_and_file(self):
        raw = json.dumps(dataset(evaluated("DET-002", "opaque", False, False))).encode()
        result = self.invoke(raw)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["targets"]["DET-002"]["metrics"]["true_negative"], 1)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "private.json"
            path.write_bytes(raw)
            result = self.invoke(b"", str(path))
            self.assertEqual(result.returncode, 0)
            self.assertNotIn(b"private.json", result.stdout)

    def test_cli_rejects_duplicate_json_fields_and_invalid_data_without_echo(self):
        for raw in (b'{"schema_version":"1.0","schema_version":"PRIVATE-DUP"}',
                    b'{"cases":NaN}', b'PRIVATE-RAW', b"\xff", b" " * (2 * 1024 * 1024 + 1)):
            result = self.invoke(raw)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")
            self.assertNotIn(b"PRIVATE-", result.stderr)

    def test_cli_missing_path_no_private_path_echo(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / "PRIVATE-MISSING.json")
            result = self.invoke(b"", path)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn(b"PRIVATE-", result.stderr)


if __name__ == "__main__":
    unittest.main()
