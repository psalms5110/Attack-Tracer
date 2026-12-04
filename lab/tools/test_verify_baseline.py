"""Offline regression tests for BASE-001 consistency verification."""

from dataclasses import replace
from datetime import timedelta
from pathlib import Path
import tempfile
import unittest

from lab.tools.verify_baseline import (
    LAB_DIR, main, read_nginx, read_suricata, read_truth, verify,
)


class BaselineVerificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.truth = read_truth(LAB_DIR / "scenarios/baseline/ground-truth.csv")
        cls.nginx = read_nginx(LAB_DIR / "samples/nginx/baseline-001.log")
        cls.suricata, cls.ignored = read_suricata(LAB_DIR / "samples/suricata/baseline-001.jsonl")

    def test_reference_dataset_has_nine_corresponding_requests(self):
        result = verify(self.truth, self.nginx, self.suricata, ignored_eve=self.ignored)
        self.assertTrue(result.ok, result.issues)
        self.assertEqual((result.expected, result.nginx, result.suricata), (9, 9, 9))
        self.assertEqual(sum(e.method == "POST" for e in self.nginx), 1)
        self.assertEqual(sum(e.status == 302 for e in self.suricata), 1)

    def test_missing_request_is_reported(self):
        result = verify(self.truth, self.nginx[:-1], self.suricata)
        self.assertFalse(result.ok)
        self.assertTrue(any("nginx: missing" in e for e in result.issues))

    def test_extra_request_is_reported(self):
        result = verify(self.truth, self.nginx + [self.nginx[0]], self.suricata)
        self.assertFalse(result.ok)
        self.assertTrue(any("unmatched extra" in e for e in result.issues))

    def test_time_shift_exceeds_tolerance(self):
        shifted = self.suricata.copy()
        shifted[0] = replace(shifted[0], timestamp=shifted[0].timestamp + timedelta(seconds=10))
        result = verify(self.truth, self.nginx, shifted)
        self.assertFalse(result.ok)
        self.assertTrue(any("suricata: missing" in e for e in result.issues))

    def test_status_disagreement_is_reported(self):
        altered = self.suricata.copy()
        altered[0] = replace(altered[0], status=403)
        result = verify(self.truth, self.nginx, altered)
        self.assertEqual(len(result.issues), 1)
        self.assertIn("HTTP status mismatch", result.issues[0])

    def test_malformed_nginx_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "access.log"
            path.write_text("this is not an nginx access line\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unsupported"):
                read_nginx(path)

    def test_malformed_suricata_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "eve.jsonl"
            path.write_text('{"event_type":"http"\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "invalid JSON"):
                read_suricata(path)

    def test_non_http_suricata_events_are_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "eve.jsonl"
            path.write_text('{"event_type":"alert"}\n' +
                            (LAB_DIR / "samples/suricata/baseline-001.jsonl").read_text(encoding="utf-8"),
                            encoding="utf-8")
            events, ignored = read_suricata(path)
            self.assertEqual((len(events), ignored), (9, 1))

    def test_unsafe_tolerance_rejected(self):
        with self.assertRaisesRegex(ValueError, "tolerance_seconds"):
            verify(self.truth, self.nginx, self.suricata, tolerance_seconds=-1)

    def test_ambiguous_equal_requests_not_guessed(self):
        # Two distinct recorded actions at the same time and target.
        truth = [self.truth[0], replace(self.truth[0], line=100)]
        nginx = [self.nginx[0], replace(self.nginx[0], line=100)]
        suricata = [self.suricata[0], replace(self.suricata[0], line=100)]
        result = verify(truth, nginx, suricata)
        self.assertFalse(result.ok)
        self.assertTrue(any("ambiguous match" in issue for issue in result.issues))

    def test_shuffled_rows_do_not_change_valid_result(self):
        result = verify(self.truth[::-1], self.nginx[::-1], self.suricata[::-1])
        self.assertTrue(result.ok, result.issues)

    def test_invalid_nginx_status_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "access.log"
            sample = (LAB_DIR / "samples/nginx/baseline-001.log").read_text(encoding="utf-8")
            path.write_text(sample.replace('HTTP/1.1" 200 ', 'HTTP/1.1" 999 ', 1), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "invalid HTTP status"):
                read_nginx(path)

    def test_missing_eve_type_rejected_not_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "eve.jsonl"
            path.write_text('{}\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "invalid event_type"):
                read_suricata(path)

    def test_invalid_tolerance_types_rejected(self):
        for value in (True, float("nan"), float("inf"), "2"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                verify(self.truth, self.nginx, self.suricata, value)

    def test_command_line_passes_on_reference_dataset(self):
        self.assertEqual(main([]), 0)


if __name__ == "__main__":
    unittest.main()
