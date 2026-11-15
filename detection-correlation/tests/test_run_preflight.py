"""Synthetic checks for claimed single-Run evidence scope, never real Lab proof."""
from __future__ import annotations

import contextlib
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from detection_engine.run_preflight import main, preflight_run_evidence
from test_recon_web import CorrelationGateTests


class RunEvidencePreflightTests(unittest.TestCase):
    def setUp(self):
        fixture = CorrelationGateTests()
        fixture.setUp()
        self.events = fixture.events
        self.detections = fixture.detections
        self.manifest = fixture.manifest

    def inspect(self, *, events=None, detections=None, manifest=None):
        return preflight_run_evidence(
            self.events if events is None else events,
            self.detections if detections is None else detections,
            verified_run=self.manifest if manifest is None else manifest,
        )

    def test_valid_synthetic_one_run_replays_recon_web(self):
        result = self.inspect()
        self.assertEqual(result["status"], "structural_preflight_only")
        self.assertEqual(result["manifest_event_count"], 5)
        self.assertEqual(result["supplied_in_scope_event_count"], 5)
        self.assertEqual(result["supported_in_scope_detection_count"], 2)
        self.assertEqual(result["recon_web_candidate_count"], 1)
        self.assertEqual(len(result["recon_web_reason_ids"]), 1)
        self.assertFalse(result["external_run_review_verified_by_code"])
        output = json.dumps(result)
        self.assertNotIn("192.0.2.10", output)
        self.assertNotIn("private/", output)
        self.assertNotIn("synthetic-one-run", output)

    def test_reordered_inputs_do_not_change_summary(self):
        self.assertEqual(
            self.inspect(),
            self.inspect(events=list(reversed(self.events)),
                         detections=list(reversed(self.detections))),
        )

    def test_absent_manifest_cannot_pass(self):
        with self.assertRaisesRegex(ValueError, "manifest is required"):
            preflight_run_evidence(self.events, self.detections, verified_run=None)

    def test_false_attestation_flag_cannot_pass(self):
        for key in ("clock_alignment_checked", "identity_mapping_checked"):
            m = dict(self.manifest, **{key: False})
            with self.subTest(key=key):
                with self.assertRaisesRegex(ValueError, "unverified"):
                    self.inspect(manifest=m)

    def test_manifest_event_missing_from_input_rejected(self):
        with self.assertRaisesRegex(ValueError, "manifest references missing Event"):
            self.inspect(events=self.events[:-1])

    def test_manifest_event_not_in_local_event_input_rejected(self):
        m = copy.deepcopy(self.manifest)
        m["event_ids"].append("evt_unprovided")
        with self.assertRaisesRegex(ValueError, "manifest references missing Event"):
            self.inspect(manifest=m)

    def test_duplicate_manifest_event_rejected(self):
        m = copy.deepcopy(self.manifest)
        m["event_ids"].append(m["event_ids"][0])
        with self.assertRaisesRegex(ValueError, "manifest.event_ids"):
            self.inspect(manifest=m)

    def test_missing_attested_raw_ref_rejected(self):
        events = copy.deepcopy(self.events)
        events[0]["raw_ref"] = None
        with self.assertRaisesRegex(ValueError, "raw evidence reference"):
            self.inspect(events=events)

    def test_invalid_attested_timestamp_rejected(self):
        events = copy.deepcopy(self.events)
        events[0]["timestamp"] = "2026-11-14T10:00:00"
        with self.assertRaisesRegex(ValueError, "timestamp"):
            self.inspect(events=events)

    def test_supported_detection_spanning_runs_rejected(self):
        dets = copy.deepcopy(self.detections)
        dets[0]["event_ids"].append("evt_other_run")
        with self.assertRaisesRegex(ValueError, "crosses attested Run boundary"):
            self.inspect(detections=dets)

    def test_unrelated_events_and_detections_are_excluded(self):
        other_event = copy.deepcopy(self.events[-1])
        other_event["event_id"] = "out_of_scope"
        other_detection = copy.deepcopy(self.detections[-1])
        other_detection["detection_id"] = "other_detection"
        other_detection["event_ids"] = ["out_of_scope"]
        result = self.inspect(
            events=self.events + [other_event],
            detections=self.detections + [other_detection],
        )
        self.assertEqual(result["recon_web_candidate_count"], 1)
        self.assertEqual(result["out_of_scope_event_count"], 1)
        self.assertEqual(result["out_of_scope_detection_count"], 1)

    def test_unrelated_missing_event_detection_does_not_poison_run(self):
        det = copy.deepcopy(self.detections[-1])
        det["detection_id"] = "out_of_scope_missing"
        det["event_ids"] = ["evt_not_loaded"]
        result = self.inspect(detections=self.detections + [det])
        self.assertEqual(result["recon_web_candidate_count"], 1)
        self.assertEqual(result["out_of_scope_detection_count"], 1)

    def test_duplicate_event_or_detection_identity_rejected(self):
        with self.assertRaisesRegex(ValueError, "event_id"):
            self.inspect(events=self.events + [self.events[0]])
        with self.assertRaisesRegex(ValueError, "detection_id"):
            self.inspect(detections=self.detections + [self.detections[0]])

    def test_changed_web_endpoint_yields_no_candidate(self):
        events = copy.deepcopy(self.events)
        events[-1]["dst_ip"] = "192.0.2.123"
        result = self.inspect(events=events)
        self.assertEqual(result["recon_web_candidate_count"], 0)
        self.assertEqual(result["recon_web_reason_ids"], [])

    def test_input_objects_remain_unchanged(self):
        before = copy.deepcopy((self.events, self.detections, self.manifest))
        self.inspect()
        self.assertEqual((self.events, self.detections, self.manifest), before)

    def test_cli_outputs_safe_summary(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            events_path = root / "events.jsonl"
            detections_path = root / "detections.jsonl"
            manifest_path = root / "manifest.json"
            events_path.write_text(
                "\n".join(json.dumps(x) for x in self.events) + "\n", encoding="utf-8"
            )
            detections_path.write_text(
                "\n".join(json.dumps(x) for x in self.detections) + "\n", encoding="utf-8"
            )
            manifest_path.write_text(json.dumps(self.manifest), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main([
                    "--events", str(events_path),
                    "--detections", str(detections_path),
                    "--verified-run", str(manifest_path),
                ])
            self.assertEqual(code, 0)
            result = json.loads(output.getvalue())
            self.assertEqual(result["recon_web_candidate_count"], 1)
            self.assertNotIn("private/", output.getvalue())
            self.assertNotIn("192.0.2.10", output.getvalue())

    def test_cli_error_does_not_echo_secrets(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            events_path = root / "secret-canary-events.jsonl"
            detections_path = root / "detections.jsonl"
            manifest_path = root / "manifest.json"
            events_path.write_text('{"access_token":"private-canary"\n', encoding="utf-8")
            detections_path.write_text("", encoding="utf-8")
            manifest_path.write_text(json.dumps(self.manifest), encoding="utf-8")
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                code = main([
                    "--events", str(events_path),
                    "--detections", str(detections_path),
                    "--verified-run", str(manifest_path),
                ])
            self.assertEqual(code, 1)
            self.assertIn("failed", stderr.getvalue())
            self.assertNotIn("private-canary", stderr.getvalue())
            self.assertNotIn("secret-canary", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
