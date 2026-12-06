"""Unit tests use fabricated Events; they are not actual WEB-001 experiment results."""
import contextlib
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "detection-correlation"))

from detection_engine.correlation import correlate_det002, main


def event(event_id, source_type, timestamp, *, url="/vulnerabilities/sqli/?id=1%27", method="GET", ip="192.0.2.10", status=200):
    return {
        "schema_version": "0.1.0", "event_id": event_id,
        "source_type": source_type, "timestamp": timestamp,
        "event_category": "web", "event_action": "http_request", "src_ip": ip,
        "http": {"method": method, "url_path": url, "status_code": status},
    }


def detection(event_id, det_id):
    return {"rule_id": "DET-002", "detection_id": det_id, "event_ids": [event_id]}


class CorrelationTests(unittest.TestCase):
    def setUp(self):
        self.n = event("evt_n", "nginx", "2026-10-24T17:47:48Z")
        self.s = event("evt_s", "suricata", "2026-10-24T17:47:48.211Z")
        self.nd = detection("evt_n", "det_n")
        self.sd = detection("evt_s", "det_s")

    def run_pair(self, n=None, s=None, nd=None, sd=None):
        return correlate_det002(
            [self.n] if n is None else n,
            [self.s] if s is None else s,
            [self.nd] if nd is None else nd,
            [self.sd] if sd is None else sd,
        )

    def test_match_is_inferred_candidate_with_explanation(self):
        result = self.run_pair()
        self.assertEqual(len(result), 1)
        item = result[0]
        self.assertEqual(item["evidence_kind"], "inferred")
        self.assertEqual(item["relation_type"], "candidate_same_http_request")
        self.assertEqual(item["event_ids"], ["evt_n", "evt_s"])
        self.assertEqual(item["detection_ids"], ["det_n", "det_s"])
        self.assertEqual(item["matching_criteria"]["timestamp_delta_seconds"], 0.211)
        self.assertNotIn("192.0.2.10", json.dumps(item))
        self.assertNotIn("id=1%27", json.dumps(item))

    def test_reason_id_is_deterministic(self):
        a = self.run_pair()[0]["reason_id"]
        b = self.run_pair()[0]["reason_id"]
        self.assertEqual(a, b)

    def test_different_url_not_matched(self):
        self.s["http"]["url_path"] = "/vulnerabilities/sqli/?id=2%27"
        self.assertEqual(self.run_pair(), [])

    def test_different_method_not_matched(self):
        self.s["http"]["method"] = "POST"
        self.assertEqual(self.run_pair(), [])

    def test_different_status_not_matched(self):
        self.s["http"]["status_code"] = 403
        self.assertEqual(self.run_pair(), [])

    def test_different_ip_not_matched(self):
        self.s["src_ip"] = "192.0.2.99"
        self.assertEqual(self.run_pair(), [])

    def test_outside_window_not_matched(self):
        self.s["timestamp"] = "2026-10-24T17:47:52Z"
        self.assertEqual(self.run_pair(), [])

    def test_ambiguous_candidates_not_guessed(self):
        s2 = event("evt_s2", "suricata", "2026-10-24T17:47:48.400Z")
        self.assertEqual(self.run_pair(s=[self.s, s2], sd=[self.sd, detection("evt_s2", "det_s2")]), [])

    def test_duplicate_event_id_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate event_id"):
            self.run_pair(n=[self.n, self.n])

    def test_missing_event_ref_rejected(self):
        with self.assertRaisesRegex(ValueError, "exactly one existing Event"):
            self.run_pair(nd=[detection("missing", "det_n")])

    def test_duplicate_detection_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate DET-002"):
            self.run_pair(nd=[self.nd, detection("evt_n", "det2")])

    def test_no_detections_gives_empty(self):
        self.assertEqual(self.run_pair(nd=[], sd=[]), [])

    def test_invalid_window_rejected(self):
        with self.assertRaisesRegex(ValueError, "window_seconds"):
            correlate_det002([self.n], [self.s], [self.nd], [self.sd], window_seconds=11)

    def test_exact_time_window_boundary_matches(self):
        self.s["timestamp"] = "2026-10-24T17:47:51Z"
        result = self.run_pair()
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["matching_criteria"]["timestamp_delta_seconds"], 3.0)

    def test_just_outside_time_window_does_not_match(self):
        self.s["timestamp"] = "2026-10-24T17:47:51.000001Z"
        self.assertEqual(self.run_pair(), [])

    def test_many_to_many_identical_requests_remain_unpaired(self):
        n2 = event("evt_n2", "nginx", "2026-10-24T17:47:48.100Z")
        s2 = event("evt_s2", "suricata", "2026-10-24T17:47:48.300Z")
        result = self.run_pair(
            n=[self.n, n2], s=[self.s, s2],
            nd=[self.nd, detection("evt_n2", "det_n2")],
            sd=[self.sd, detection("evt_s2", "det_s2")],
        )
        self.assertEqual(result, [])

    def test_unambiguous_pair_survives_unrelated_ambiguous_requests(self):
        n2 = event("evt_n2", "nginx", "2026-10-24T17:48:48Z")
        s2 = event("evt_s2", "suricata", "2026-10-24T17:48:48.100Z")
        s3 = event("evt_s3", "suricata", "2026-10-24T17:48:48.200Z")
        result = self.run_pair(
            n=[self.n, n2], s=[self.s, s2, s3],
            nd=[self.nd, detection("evt_n2", "det_n2")],
            sd=[self.sd, detection("evt_s2", "det_s2"),
                detection("evt_s3", "det_s3")],
        )
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["event_ids"], ["evt_n", "evt_s"])

    def test_duplicate_detection_id_across_events_rejected(self):
        n2 = event("evt_n2", "nginx", "2026-10-24T17:47:49Z")
        with self.assertRaisesRegex(ValueError, "duplicate.*detection_id"):
            self.run_pair(
                n=[self.n, n2],
                nd=[self.nd, detection("evt_n2", "det_n")],
            )

    def test_duplicate_event_id_across_sources_rejected_even_without_detections(self):
        self.s["event_id"] = self.n["event_id"]
        with self.assertRaisesRegex(ValueError, "duplicate event_id across sources"):
            self.run_pair(nd=[], sd=[])

    def test_duplicate_detection_id_across_sources_rejected(self):
        self.sd["detection_id"] = self.nd["detection_id"]
        with self.assertRaisesRegex(ValueError, "duplicate DET-002 detection_id across sources"):
            self.run_pair()

    def test_invalid_identity_text_rejected_before_pairing(self):
        for bad in ("", " ", " evt", "evt ", "a\x00b", "\ud800", "\udfff", None, 7):
            with self.subTest(identity=repr(bad)):
                with self.assertRaisesRegex(ValueError, "invalid event_id"):
                    self.run_pair(n=[dict(self.n, event_id=bad)])
                with self.assertRaisesRegex(ValueError, "invalid detection_id"):
                    self.run_pair(nd=[dict(self.nd, detection_id=bad)])
                with self.assertRaisesRegex(ValueError, "exactly one existing Event"):
                    self.run_pair(nd=[dict(self.nd, event_ids=[bad])])

    def test_nonobject_input_rejected_cleanly(self):
        for bad in (None, [], 7, "PRIVATE_CANARY"):
            with self.subTest(kind=type(bad).__name__):
                with self.assertRaisesRegex(ValueError, "expected Event object"):
                    self.run_pair(n=[bad])
                with self.assertRaisesRegex(ValueError, "expected Detection object"):
                    self.run_pair(nd=[bad])

    def test_oversized_integer_window_rejected_without_overflow(self):
        with self.assertRaisesRegex(ValueError, "window_seconds"):
            correlate_det002([self.n], [self.s], [self.nd], [self.sd],
                             window_seconds=10**1000)

    def test_nonstring_event_reference_rejected_cleanly(self):
        invalid = {"rule_id": "DET-002", "detection_id": "det_n", "event_ids": [["evt_n"]]}
        with self.assertRaisesRegex(ValueError, "exactly one existing Event"):
            self.run_pair(nd=[invalid])

    def test_non_finite_time_windows_rejected(self):
        for window in (float("nan"), float("inf"), float("-inf"), True):
            with self.subTest(window=window):
                with self.assertRaisesRegex(ValueError, "window_seconds"):
                    correlate_det002(
                        [self.n], [self.s], [self.nd], [self.sd],
                        window_seconds=window,
                    )

    def test_cli_writes_one_jsonl_record(self):
        with tempfile.TemporaryDirectory() as temp:
            d = Path(temp)
            files = {
                "events-nginx": [self.n], "events-suricata": [self.s],
                "detections-nginx": [self.nd], "detections-suricata": [self.sd],
            }
            arguments = []
            for name, values in files.items():
                path = d / (name + ".jsonl")
                path.write_text("\n".join(json.dumps(v) for v in values) + "\n", encoding="utf-8")
                arguments += ["--" + name, str(path)]
            capture = io.StringIO()
            with contextlib.redirect_stdout(capture):
                code = main(arguments)
            self.assertEqual(code, 0)
            rows = capture.getvalue().splitlines()
            self.assertEqual(len(rows), 1)
            self.assertEqual(json.loads(rows[0])["event_ids"], ["evt_n", "evt_s"])

    def test_timestamp_format_error_does_not_match(self):
        self.s["timestamp"] = "not-a-timestamp"
        with self.assertRaisesRegex(ValueError, "timestamp"):
            self.run_pair()


if __name__ == "__main__":
    unittest.main()
