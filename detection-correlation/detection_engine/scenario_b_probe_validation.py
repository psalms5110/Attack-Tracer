"""Private five-export sensor probe verification; never compose an Incident."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

from app.ingestion.auditd import ingest_auditd_file
from app.ingestion.pipeline import ingest_nginx_file, ingest_suricata_file
from .host import ServiceIdentity, detect_det003, SHELLS
from .outbound import ReviewedOutboundEndpoint, detect_det004
from .recon import detect_det001
from .rules import detect_det002
from .host_outbound import _outbound_time
from .scenario_b_runner import _validator, _validate
from .recon_web import _utc

FILES = {
    "nginx_inbound": "nginx-inbound.log",
    "suricata_inbound": "suricata-inbound.jsonl",
    "suricata_outbound": "suricata-outbound.jsonl",
    "audit_host": "audit-host.log",
    "audit_outbound": "audit-outbound.log",
}
# The operator's preserved independent normal probes, not a generic dataset.
EXPECTED_LINES = dict(zip(FILES, (1, 4, 3, 14, 7)))
EXPECTED_EVENTS = dict(zip(FILES, (1, 4, 3, 2, 0)))
LIMIT = 1024 * 1024


def _private_file(path):
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
            or info.st_mode & 0o077 or info.st_nlink != 1
            or not 0 < info.st_size <= LIMIT):
        raise ValueError("private regular bounded probe file required")
    return path


def _read_inputs(directory):
    root = Path(directory)
    if root.is_symlink() or not root.is_absolute() or root.resolve() != root:
        raise ValueError("canonical private directory required")
    info = root.stat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("private directory required")
    if any((p / ".git").exists() for p in (root, *root.parents)):
        raise ValueError("probe evidence must remain outside Git")
    manifest = _private_file(root / "SHA256SUMS").read_bytes()
    expected = {}
    for line in manifest.decode("utf-8").split("\n"):
        if not line:
            continue
        m = re.fullmatch(r"([0-9a-f]{64}) [ *](.+)", line)
        if m is None:
            raise ValueError("invalid checksum manifest")
        # Absolute paths in the AWS manifest are not opened on the client.
        filename = Path(m[2]).name
        if filename not in FILES.values() or filename in expected:
            raise ValueError("invalid checksum membership")
        expected[filename] = m[1]
    if set(expected) != set(FILES.values()):
        raise ValueError("incomplete checksum manifest")
    paths = {key: _private_file(root / filename) for key, filename in FILES.items()}
    snapshots = {key: path.read_bytes() for key, path in paths.items()}
    if any(hashlib.sha256(data).hexdigest() != expected[FILES[key]]
           for key, data in snapshots.items()):
        raise ValueError("probe checksum mismatch")
    return paths, snapshots, manifest


def validate_probes(directory, *, host, euid, internal_ip, external_ip, port):
    """Check the known benign probe shape, not independent truth or causality."""
    paths, before, manifest = _read_inputs(directory)
    identity = ServiceIdentity("probe-audit-host", host, euid)
    endpoint = ReviewedOutboundEndpoint(
        "probe-suricata-outbound", internal_ip, external_ip, "TCP", port)
    # Each file is its own partition. No reviewed manifest or cross-probe links.
    reports = {
        "nginx_inbound": ingest_nginx_file(paths["nginx_inbound"], source_id="probe-nginx-inbound"),
        "suricata_inbound": ingest_suricata_file(paths["suricata_inbound"], source_id="probe-suricata-inbound"),
        "suricata_outbound": ingest_suricata_file(paths["suricata_outbound"], source_id=endpoint.source_id),
        "audit_host": ingest_auditd_file(paths["audit_host"], source_id=identity.source_id, host=host),
        "audit_outbound": ingest_auditd_file(paths["audit_outbound"], source_id="probe-audit-outbound", host=host),
    }
    _, after, after_manifest = _read_inputs(directory)
    if before != after or manifest != after_manifest:
        raise ValueError("probe input changed")
    ev_validator, det_validator = _validator("common-event"), _validator("detection-result")
    counts, detections, events = {}, {}, {}
    seen = set()
    for key, report in reports.items():
        errors = Counter(e.error_type for e in report.errors)
        schema_errors = 0
        for e in report.events:
            try:
                _validate(ev_validator, e)
                _utc(e["timestamp"])
                if e["event_id"] in seen:
                    raise ValueError("duplicate Event")
                seen.add(e["event_id"])
            except (ValueError, TypeError):
                schema_errors += 1
        counts[key] = {
            "lines": before[key].count(b"\n") + int(not before[key].endswith(b"\n")),
            "normalized": len(report.events),
            "outside_projection": getattr(report, "skipped_records", 0),
            "ingestion_errors": len(report.errors),
            "error_types": dict(errors),
            "schema_errors": schema_errors,
        }
        events[key] = report.events
    usable = all(not c["ingestion_errors"] and not c["schema_errors"] for c in counts.values())
    matches = {}
    delay = None
    if usable:
        found = {
            "DET-001": [d for key in ("suricata_inbound", "suricata_outbound")
                        for d in detect_det001(events[key])],
            "DET-002": [d for key in ("nginx_inbound", "suricata_inbound", "suricata_outbound")
                        for e in events[key] if (d := detect_det002(e)) is not None],
            "DET-003": [d for e in events["audit_host"]
                        if (d := detect_det003(e, identity=identity)) is not None],
            "DET-004": [d for e in events["suricata_outbound"]
                        if (d := detect_det004(e, endpoint=endpoint)) is not None],
        }
        for key, items in found.items():
            for d in items:
                _validate(det_validator, d)
            detections[key] = len(items)
        host_events = events["audit_host"]
        matches["shell_and_id_observed"] = (
            sum(e["process"] in SHELLS and e["source_fields"]["euid"] == euid
                and e["source_fields"]["success"] is True for e in host_events) == 1
            and sum(e["process"] == "/usr/bin/id" and e["source_fields"]["euid"] == euid
                    and e["source_fields"]["success"] is True for e in host_events) == 1)
        for key, status in (("nginx_inbound", 302), ("suricata_inbound", 302),
                            ("suricata_outbound", 200)):
            matches[key + "_normal_http"] = sum(
                e["http"] == {"method": "GET", "url_path": "/", "status_code": status}
                for e in events[key]) == 1
        flow_ids = {eid for d in found["DET-004"] for eid in d["event_ids"]}
        matched_flows = [e for e in events["suricata_outbound"] if e["event_id"] in flow_ids]
        if len(matched_flows) == 1:
            try:
                _, delay = _outbound_time(matched_flows[0])
            except ValueError:
                delay = None
        matches["outbound_flow_interval_available"] = delay is not None
    shape = all(counts[key]["lines"] == EXPECTED_LINES[key]
                and counts[key]["normalized"] == EXPECTED_EVENTS[key]
                for key in FILES)
    shape = shape and counts["audit_host"]["outside_projection"] == 12 and counts["audit_outbound"]["outside_projection"] == 7
    ok = (usable and shape and all(matches.values()) and detections ==
          {"DET-001": 0, "DET-002": 0, "DET-003": 1, "DET-004": 1})
    return {
        "schema_version": "1.0",
        "status": "expected_probe_results" if ok else "needs_attention",
        "checksum_files_verified": len(FILES),
        "files": counts,
        "detections": detections if usable else None,
        "expected_shape_matched": shape,
        "observation_checks": matches,
        "outbound_report_delay_seconds": None if delay is None else round(delay, 6),
        "incident_created": False,
        "database_written": False,
        "capture_completeness_verified": False,
        "ground_truth_verified": False,
    }


def main(argv=None):
    p = argparse.ArgumentParser(description="Verify five private independent benign probe exports")
    p.add_argument("--evidence-dir", type=Path, required=True)
    p.add_argument("--auditd-host", required=True)
    p.add_argument("--service-euid", type=int, required=True)
    p.add_argument("--internal-ip", required=True)
    p.add_argument("--external-ip", required=True)
    p.add_argument("--port", type=int, required=True)
    a = p.parse_args(argv)
    try:
        report = validate_probes(a.evidence_dir, host=a.auditd_host, euid=a.service_euid,
                                 internal_ip=a.internal_ip, external_ip=a.external_ip, port=a.port)
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0 if report["status"] == "expected_probe_results" else 3
    except (OSError, ValueError, TypeError, KeyError):
        print("Probe validation failed: invalid or unreadable input.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
