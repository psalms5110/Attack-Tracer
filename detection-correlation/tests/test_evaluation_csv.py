"""Synthetic regression cases; no actual labels or evidence."""
import csv
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from detection_engine.evaluation import evaluate_binary_cases
from detection_engine.evaluation_csv import HEADER, report_from_csv
from detection_engine.evaluation_report import build_report, MAX_BYTES


def row(**changes):
    return dict(dict(zip(HEADER, (
        "DET-003", "case-1", "PRIVATE-RUN", "defined, opportunity",
        "PRIVATE-GROUND-TRUTH", "PRIVATE-REVIEWER", "true",
        "PRIVATE-PREDICTION", "false", "evaluated", "", "0.1.0", "PRIVATE-POLICY",
    ))), **changes)


def encode(*rows, header=HEADER, bom=False):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=header)
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8-sig" if bom else "utf-8")


class EvaluationCsvTests(unittest.TestCase):
    def test_matches_json_report_and_omits_private_context(self):
        rows = [row(), row(target="DET-004", actual_positive="false", predicted_positive="true"),
                row(target="CORR-WEB-HOST", status="excluded", actual_positive="",
                    predicted_positive="", ground_truth_basis="", prediction_basis="",
                    exclusion_reason="missing_evidence")]
        result = report_from_csv(encode(*rows, bom=True), dataset_kind="synthetic")
        expected = build_report({"schema_version": "1.1", "dataset_kind": "synthetic",
                                 "cases": [
            {"target": "DET-003", "case_id": "case-1", "status": "evaluated",
             "actual_positive": True, "predicted_positive": False},
            {"target": "DET-004", "case_id": "case-1", "status": "evaluated",
             "actual_positive": False, "predicted_positive": True},
            {"target": "CORR-WEB-HOST", "case_id": "case-1", "status": "excluded",
             "reason": "missing_evidence"},
        ]})
        self.assertEqual(result, expected)
        self.assertNotIn("PRIVATE-", json.dumps(result))
        self.assertNotIn("case-1", json.dumps(result))

    def test_reject_unreviewed_or_ambiguous_rows(self):
        bad_rows = [
            row(actual_positive=""), row(predicted_positive="0"),
            row(actual_positive="TRUE"), row(reviewer=" "),
            row(ground_truth_basis=""), row(prediction_basis=""),
            row(run_id=""), row(rule_version=""), row(policy_ref=""),
            row(case_id=" case-1"), row(status="pending"),
            row(exclusion_reason="missing_evidence"),
            row(status="excluded", exclusion_reason="missing_evidence"),
            row(status="excluded", actual_positive="", predicted_positive="",
                exclusion_reason="unknown"),
            row(target="unknown"),
        ]
        for bad in bad_rows:
            with self.subTest(index=bad_rows.index(bad)):
                with self.assertRaises(ValueError):
                    report_from_csv(encode(bad), dataset_kind="synthetic")
        for raw in (encode(), encode(row(), row()), b"run_id,expected_label\na,normal\n",
                    encode(row()) + b"extra\n", b"\xff", b" " * (MAX_BYTES + 1),
                    encode(row()).replace(b"PRIVATE-RUN", b"PRIVATE-\x00RUN")):
            with self.assertRaises(ValueError):
                report_from_csv(raw, dataset_kind="synthetic")
        with self.assertRaises(ValueError):
            report_from_csv(encode(row()), dataset_kind="unknown")

    def test_case_id_integrity_across_input_formats(self):
        def binary(case_id):
            return dict(case_id=case_id, actual_positive=True, predicted_positive=True)

        def evaluated(case_id, target="DET-003"):
            return dict(binary(case_id), target=target, status="evaluated")

        def report(*cases, version="1.1"):
            return build_report(dict(schema_version=version, dataset_kind="synthetic",
                                     cases=list(cases)))

        for invalid in ("", " ", " case-1", "case-1 ", "case-1\t", "\u00a0case-1", "case-1\x00"):
            with self.subTest(invalid=repr(invalid)):
                with self.assertRaises(ValueError):
                    evaluate_binary_cases([binary("case-1"), binary(invalid)])
                for version, target in (("1.0", "DET-001"), ("1.1", "DET-003")):
                    with self.assertRaises(ValueError):
                        report(evaluated("case-1", target), evaluated(invalid, target),
                               version=version)
                    with self.assertRaises(ValueError):
                        report(dict(target=target, case_id=invalid, status="excluded",
                                    reason="missing_evidence"), version=version)
                with self.assertRaises(ValueError):
                    report_from_csv(encode(row(), row(case_id=invalid)), dataset_kind="synthetic")

        # Case-sensitive opaque IDs and cross-target reuse remain valid.
        ids = ("case-1", "Case-1", "case 1")
        self.assertEqual(evaluate_binary_cases([binary(i) for i in ids])["case_count"], 3)
        expected = report(*(evaluated(i) for i in ids), evaluated("case-1", "DET-004"))
        actual = report_from_csv(encode(*(row(case_id=i, predicted_positive="true") for i in ids),
                                        row(target="DET-004", predicted_positive="true")),
                                 dataset_kind="synthetic")
        self.assertEqual(actual, expected)
        self.assertEqual(actual["evaluated_cases"], 4)
        self.assertNotIn("case-1", json.dumps(actual))

    def test_cli_file_and_stdin_no_private_echo(self):
        args = [sys.executable, "-m", "detection_engine.evaluation_csv"]
        opts = dict(cwd=ROOT, env={**os.environ, "PYTHONPATH": str(ROOT)},
                    capture_output=True, timeout=15)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "PRIVATE-FILE.csv"
            path.write_bytes(encode(row()))
            for name, raw in ((str(path), b""), ("-", encode(row()))):
                result = subprocess.run(args + [name, "--dataset-kind", "lab_reviewed"],
                                        input=raw, **opts)
                self.assertEqual(result.returncode, 0)
                report = json.loads(result.stdout)
                self.assertFalse(report["provenance_verified_by_tool"])
                self.assertEqual(report["targets"]["DET-003"]["metrics"]["false_negative"], 1)
                self.assertNotIn(b"PRIVATE-", result.stdout)
            result = subprocess.run(args + ["-", "--dataset-kind", "synthetic"],
                                    input=b"PRIVATE-INVALID", **opts)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")
            self.assertNotIn(b"PRIVATE-", result.stderr)


if __name__ == "__main__":
    unittest.main()
