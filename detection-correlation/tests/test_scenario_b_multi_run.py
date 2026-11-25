"""Synthetic independent Run aggregation tests."""
import contextlib
import copy
from dataclasses import asdict
import io
import json
from pathlib import Path
import tempfile
import unittest

from detection_engine.evaluation import metrics_from_counts
from detection_engine.scenario_b_runner import analyze_reviewed_run
from detection_engine.scenario_b_replay import verify_reviewed_report
from detection_engine.scenario_b_multi_run import evaluate_multiple_runs, main
import test_scenario_b as fixture


def run(suffix, *, labels=(True, True), kind="synthetic", partial_coverage=False):
    # Independent synthetic normal/positive web observations with unique references.
    # No complete candidate; use the existing reviewed policy from the fixture.
    sample = fixture.ScenarioBTests()
    sample.setUp()
    events = [fixture.web("web_" + suffix + str(i), "suricata", 100 + i)
              for i in range(len(labels))]
    for event in events:
        event["raw_ref"]["source_id"] = "private_partition_" + suffix
    review = dict(verified_run=dict(sample.manifest, run_id="private_run_" + suffix,
                                    event_ids=[e["event_id"] for e in events]),
                  identity=asdict(sample.identity), endpoint=asdict(sample.endpoint),
                  web_host_links=[], host_outbound_links=[])
    report = analyze_reviewed_run(events, review, detected_at=fixture.BASE)
    receipt = verify_reviewed_report(events, review, report)
    cases = [dict(target="DET-002", case_id=str(i), status="evaluated",
                  event_ids=[event["event_id"]], reviewer="PRIVATE-REVIEWER",
                  actual_positive=label, ground_truth_basis="PRIVATE-GROUND-TRUTH")
             for i, (event, label) in enumerate(zip(events, labels))]
    if partial_coverage:
        cases.pop()
    return dict(events=events, review=review, report=report, receipt=receipt,
                labels=dict(schema_version="1.0", dataset_kind=kind,
                            run_id=review["verified_run"]["run_id"],
                            events_sha256=receipt["events_sha256"], cases=cases))


class MultiRunTests(unittest.TestCase):
    def test_count_weighted_aggregation_and_privacy(self):
        inputs = [run("a"), run("b", labels=(False, False, False))]
        before = copy.deepcopy(inputs)
        result = evaluate_multiple_runs(inputs)
        self.assertEqual(result["run_count"], 2)
        metrics = result["targets"]["DET-002"]["metrics"]
        self.assertEqual(metrics, metrics_from_counts(2, 3, 0, 0))
        self.assertEqual(metrics["precision"], 0.4)
        self.assertEqual(result["per_run"][0]["evaluation"]["targets"]["DET-002"]["metrics"]["precision"], 1.0)
        self.assertIsNone(result["targets"]["DET-003"]["metrics"])
        self.assertFalse(result["independence_authenticated"])
        self.assertNotIn("PRIVATE-", json.dumps(result))
        self.assertNotIn("private_run_", json.dumps(result))
        self.assertEqual(inputs, before)

    def test_coverage_not_silently_dropped(self):
        result = evaluate_multiple_runs([run("a"), run("b", partial_coverage=True)])
        target = result["targets"]["DET-002"]
        self.assertEqual(target["evaluated_cases"], 3)
        self.assertEqual(target["unmatched"], 1)
        self.assertEqual(target["coverage_blocked_runs"], 1)
        self.assertIsNone(target["metrics"])

    def test_exclusions_and_undefined_metrics(self):
        a, b = run("a"), run("b")
        case = b["labels"]["cases"][0]
        case.pop("actual_positive")
        case.pop("ground_truth_basis")
        case.update(status="excluded", reason="missing_evidence")
        target = evaluate_multiple_runs([a, b])["targets"]["DET-002"]
        self.assertEqual(target["matched_excluded"], 1)
        self.assertEqual(target["excluded_cases"], 1)
        self.assertEqual(target["metrics"]["case_count"], 3)
        self.assertIsNone(target["metrics"]["false_positive_rate"])

    def test_duplicate_and_mixed_runs_rejected(self):
        a = run("a")
        for inputs in ([a], [a, a], [a, run("a", labels=(False, False))],
                       [a, run("b", kind="lab_reviewed")]):
            with self.assertRaises(ValueError):
                evaluate_multiple_runs(inputs)
        b = run("b")
        b["receipt"]["events_sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            evaluate_multiple_runs([a, b])
        for counts in ((0, 0, 0, 0), (True, 0, 0, 0), (-1, 1, 0, 1)):
            with self.assertRaises(ValueError):
                metrics_from_counts(*counts)

    def test_cli_bundles(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            args = []
            for i, item in enumerate((run("a"), run("b")), 1):
                folder = root / str(i)
                folder.mkdir()
                manifest = {}
                for key, value in item.items():
                    name = key + ".json"
                    (folder / name).write_text(
                        "".join(json.dumps(e) + "\n" for e in value)
                        if key == "events" else json.dumps(value), encoding="utf-8")
                    manifest[key] = [name] if key == "events" else name
                path = folder / "bundle.json"
                path.write_text(json.dumps(manifest), encoding="utf-8")
                args.extend(["--run", str(path)])
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(args), 0)
            self.assertEqual(json.loads(out.getvalue())["run_count"], 2)
            (root / "2" / "bundle.json").write_text("PRIVATE-BAD", encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                self.assertEqual(main(args), 2)
            self.assertEqual(out.getvalue(), "")
            self.assertNotIn("PRIVATE-", err.getvalue())


if __name__ == "__main__":
    unittest.main()
