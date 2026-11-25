"""Synthetic normalized JSONL -> offline runner -> storage projection."""
import contextlib
import copy
from dataclasses import asdict
import io
import json
from pathlib import Path
import stat
import tempfile
import unittest

from app.repositories.attack_path_repository import PostgresAttackPathRepository
from detection_engine.scenario_b_runner import analyze_reviewed_run, main
from detection_engine.scenario_b_storage import verify_scenario_b_storage
import test_scenario_b as fixture


class ScenarioBRunnerTests(unittest.TestCase):
    def setUp(self):
        self.sample = fixture.ScenarioBTests()
        self.sample.setUp()
        self.review = dict(verified_run=self.sample.manifest,
                           identity=asdict(self.sample.identity),
                           endpoint=asdict(self.sample.endpoint),
                           web_host_links=[self.sample.wh],
                           host_outbound_links=[self.sample.ho],
                           http_candidate=self.sample.http)

    def run_preview(self, events=None, review=None):
        return analyze_reviewed_run(self.sample.events if events is None else events,
                                    self.review if review is None else review,
                                    detected_at=fixture.BASE)

    def test_complete_and_replay(self):
        before = copy.deepcopy((self.sample.events, self.review))
        report = self.run_preview()
        self.assertEqual(report["status"], "candidate_preview")
        self.assertEqual(report["event_count"], 8)
        self.assertEqual(report["detection_counts"], {
            "DET-001": 1, "DET-002": 2, "DET-003": 1, "DET-004": 1})
        preview, handoff = report["canonical_preview"], report["unpersisted_storage_handoff"]
        self.assertEqual(preview, self.sample.build(http_candidate=self.sample.http))
        self.assertTrue(verify_scenario_b_storage(
            handoff, preview=preview, **self.sample.inputs(
                detections=report["detections"], http_candidate=self.sample.http)))
        graph = handoff["attack_path"]
        PostgresAttackPathRepository._validate(graph["nodes"], graph["edges"])
        self.assertEqual(len(graph["edges"]), 11)
        self.assertEqual(len(graph["nodes"]), 9)
        self.assertFalse(report["database_written"])
        self.assertFalse(report["external_review_authenticated"])
        self.assertEqual(before, (self.sample.events, self.review))
        self.assertEqual(report, self.run_preview(list(reversed(self.sample.events))))
        self.assertNotIn("PRIVATE-", json.dumps(report))

    def test_missing_link_keeps_detections_not_full_candidate(self):
        for key in ("web_host_links", "host_outbound_links"):
            report = self.run_preview(review=dict(self.review, **{key: []}))
            self.assertEqual(report["status"], "no_complete_candidate")
            self.assertEqual(len(report["detections"]), 5)
            self.assertIsNone(report["canonical_preview"])
            self.assertIsNone(report["unpersisted_storage_handoff"])

    def test_optional_http_pair_not_invented(self):
        review = dict(self.review)
        review.pop("http_candidate")
        report = self.run_preview(review=review)
        self.assertEqual(len(report["detections"]), 5)
        self.assertEqual(len(report["canonical_preview"]["incident"]["event_ids"]), 7)

    def test_manifest_membership_exact_and_unique(self):
        for events in (self.sample.events[:-1], self.sample.events + [self.sample.events[0]],
                       self.sample.events + [dict(self.sample.events[0], event_id="unreviewed")]):
            with self.assertRaises(ValueError):
                self.run_preview(events)

    def test_invalid_review_and_tampered_snapshot_rejected(self):
        for review in (dict(self.review, verified_run=None),
                       dict(self.review, host_outbound_links=None),
                       dict(self.review, invented=True)):
            with self.assertRaises(ValueError):
                self.run_preview(review=review)
        events = copy.deepcopy(self.sample.events)
        events[-1]["src_port"] = 45555
        with self.assertRaises(ValueError):
            self.run_preview(events)

    def test_schema_validation_even_for_nonmatching_events(self):
        events = copy.deepcopy(self.sample.events)
        events[0]["src_port"] = "invalid"
        with self.assertRaises(ValueError):
            self.run_preview(events)

    def test_cli_private_file_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            args = []
            for source in ("nginx", "suricata", "auditd"):
                path = root / ("events-" + source + ".jsonl")
                path.write_text("".join(json.dumps(e) + "\n" for e in self.sample.events
                                        if e["source_type"] == source), encoding="utf-8")
                args.extend(["--events", str(path)])
            review = root / "review.json"
            review.write_text(json.dumps(self.review), encoding="utf-8")
            output = root / "preview.json"
            args += ["--review", str(review), "--output", str(output),
                     "--detected-at", fixture.BASE.isoformat().replace("+00:00", "Z")]
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                self.assertEqual(main(args), 0)
            self.assertEqual(json.loads(output.read_text()), self.run_preview())
            self.assertEqual(stat.S_IMODE(output.stat().st_mode), 0o600)
            self.assertNotIn("PRIVATE-", stdout.getvalue())
            before = output.read_bytes()
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main(args), 1)
            self.assertEqual(output.read_bytes(), before)
            output.unlink()
            review.write_text('{"duplicate":1,"duplicate":2}', encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main(args), 1)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
