"""Offline raw-log to HTTP Incident candidate regression.

BASE-001 is a real, sanitized benign sample checked into the repository.
Added SQLi-looking lines are deliberately SYNTHETIC, not part of BASE-001,
WEB-001 or a reviewed Scenario B Run. Nothing connects to AWS or a DB.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "detection-correlation"))

from app.ingestion.pipeline import ingest_nginx_file, ingest_suricata_file
from detection_engine.correlation import correlate_det002
from detection_engine.incident import reconstruct_http_candidate
from detection_engine.incident_selection import select_incident_candidates
from detection_engine.rules import detect_events

NGINX_BASE = ROOT / "lab/samples/nginx/baseline-001.log"
SURICATA_BASE = ROOT / "lab/samples/suricata/baseline-001.jsonl"
URL = "/vulnerabilities/sqli/?id=1%27"
STAMP = datetime(2026, 10, 14, 12, 50, tzinfo=timezone.utc)

# These are fabricated records appended to real *benign* source fixtures.
SYNTHETIC_NGINX = (
    '192.0.2.10 - - [14/Oct/2026:12:49:10 +0000] '
    '"GET ' + URL + ' HTTP/1.1" 200 1444 "-" "synthetic-test"'
)
SYNTHETIC_SURICATA = {
    "timestamp": "2026-10-14T12:49:10.220000+0000",
    "flow_id": 1234567891011,
    "event_type": "http",
    "src_ip": "192.0.2.10",
    "src_port": 44555,
    "dest_ip": "192.0.2.20",
    "dest_port": 80,
    "proto": "TCP",
    "http": {
        "url": URL,
        "http_method": "GET",
        "status": 200,
    },
}


class RawToCandidateSmokeTests(unittest.TestCase):
    def _ingest(self, *, extra_nginx=(), extra_suricata=()):
        if not NGINX_BASE.is_file() or not SURICATA_BASE.is_file():
            self.skipTest("Checked-in sanitized BASE-001 fixtures required")
        with tempfile.TemporaryDirectory() as temp:
            ng = Path(temp) / "synthetic-nginx.log"
            su = Path(temp) / "synthetic-suricata.jsonl"
            nginx_lines = NGINX_BASE.read_text(encoding="utf-8").splitlines()
            suricata_lines = SURICATA_BASE.read_text(encoding="utf-8").splitlines()
            nginx_lines.extend(extra_nginx)
            suricata_lines.extend(json.dumps(item) for item in extra_suricata)
            ng.write_text("\n".join(nginx_lines) + "\n", encoding="utf-8")
            su.write_text("\n".join(suricata_lines) + "\n", encoding="utf-8")
            n = ingest_nginx_file(ng, source_id="BASE001-PLUS-SYNTHETIC-nginx")
            s = ingest_suricata_file(su, source_id="BASE001-PLUS-SYNTHETIC-suricata")
        self.assertEqual((len(n.errors), len(s.errors)), (0, 0))
        self.assertEqual(len(n.events), 9 + len(extra_nginx))
        self.assertEqual(len(s.events), 9 + len(extra_suricata))
        return n.events, s.events

    @staticmethod
    def _detect_and_correlate(nginx, suricata):
        nginx_dets = detect_events(nginx, detected_at=STAMP)
        suricata_dets = detect_events(suricata, detected_at=STAMP)
        candidates = correlate_det002(nginx, suricata, nginx_dets, suricata_dets)
        return nginx_dets, suricata_dets, candidates

    def test_real_benign_baseline_produces_no_incident_candidate(self):
        n, s = self._ingest()
        nd, sd, candidates = self._detect_and_correlate(n, s)
        self.assertEqual((len(nd), len(sd), len(candidates)), (0, 0, 0))

    def test_synthetic_pair_traverses_raw_ingestion_to_incident_contract(self):
        n, s = self._ingest(
            extra_nginx=[SYNTHETIC_NGINX],
            extra_suricata=[SYNTHETIC_SURICATA],
        )
        nd, sd, candidates = self._detect_and_correlate(n, s)
        self.assertEqual((len(nd), len(sd), len(candidates)), (1, 1, 1))
        events = n + s
        detections = nd + sd
        incident = reconstruct_http_candidate(candidates[0], events=events, detections=detections)
        selected = select_incident_candidates([incident], [])
        self.assertEqual(selected, [incident])
        self.assertEqual(incident["status"], "candidate")
        self.assertIsNone(incident["severity"])
        self.assertIsNone(incident["confidence"])
        self.assertEqual(len(incident["event_ids"]), 2)
        self.assertEqual(len(incident["detection_ids"]), 2)
        self.assertEqual(len(incident["correlation_reasons"]), 1)
        self.assertEqual(incident["correlation_reasons"][0]["reason_id"], candidates[0]["reason_id"])
        self.assertEqual(incident["start_time"], "2026-10-14T12:49:10Z")
        self.assertEqual(incident["end_time"], "2026-10-14T12:49:10.22Z")
        serialized = json.dumps(incident, ensure_ascii=False)
        self.assertNotIn(URL, serialized)
        self.assertNotIn("192.0.2.10", serialized)

        from jsonschema import Draft202012Validator
        schema = json.loads(
            (ROOT / "docs/specs/schemas/incident.schema.json").read_text(encoding="utf-8")
        )
        Draft202012Validator(schema).validate(incident)

    def test_single_synthetic_source_cannot_create_pair(self):
        n, s = self._ingest(extra_nginx=[SYNTHETIC_NGINX])
        nd, sd, candidates = self._detect_and_correlate(n, s)
        self.assertEqual((len(nd), len(sd), len(candidates)), (1, 0, 0))

    def test_new_duplicate_nginx_observation_invalidates_stale_candidate(self):
        n, s = self._ingest(
            extra_nginx=[SYNTHETIC_NGINX],
            extra_suricata=[SYNTHETIC_SURICATA],
        )
        nd, sd, candidates = self._detect_and_correlate(n, s)
        self.assertEqual(len(candidates), 1)
        n_after, s_after = self._ingest(
            extra_nginx=[SYNTHETIC_NGINX, SYNTHETIC_NGINX],
            extra_suricata=[SYNTHETIC_SURICATA],
        )
        nd_after, sd_after, new_candidates = self._detect_and_correlate(n_after, s_after)
        self.assertEqual(len(new_candidates), 0)
        with self.assertRaisesRegex(ValueError, "ambiguous or stale"):
            reconstruct_http_candidate(
                candidates[0],
                events=n_after + s_after,
                detections=nd_after + sd_after,
            )

    def test_new_duplicate_suricata_observation_invalidates_stale_candidate(self):
        n, s = self._ingest(
            extra_nginx=[SYNTHETIC_NGINX],
            extra_suricata=[SYNTHETIC_SURICATA],
        )
        nd, sd, candidates = self._detect_and_correlate(n, s)
        self.assertEqual(len(candidates), 1)
        n_after, s_after = self._ingest(
            extra_nginx=[SYNTHETIC_NGINX],
            extra_suricata=[SYNTHETIC_SURICATA, SYNTHETIC_SURICATA],
        )
        nd_after, sd_after, new_candidates = self._detect_and_correlate(n_after, s_after)
        self.assertEqual(len(new_candidates), 0)
        with self.assertRaisesRegex(ValueError, "ambiguous or stale"):
            reconstruct_http_candidate(
                candidates[0],
                events=n_after + s_after,
                detections=nd_after + sd_after,
            )

    def test_missing_detection_event_reference_fails_closed(self):
        n, s = self._ingest(
            extra_nginx=[SYNTHETIC_NGINX],
            extra_suricata=[SYNTHETIC_SURICATA],
        )
        nd, sd, candidates = self._detect_and_correlate(n, s)
        orphan = dict(nd[0], detection_id="det_orphan", event_ids=["evt_missing"])
        with self.assertRaisesRegex(ValueError, "missing Event"):
            reconstruct_http_candidate(
                candidates[0],
                events=n + s,
                detections=nd + sd + [orphan],
            )


if __name__ == "__main__":
    unittest.main()
