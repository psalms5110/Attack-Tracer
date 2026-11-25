"""Read-only local intake checks before reviewing a single approved RAW Run.

Linux/POSIX private export directory only. No sensor commands, network, database,
review flags, labels, detections, or persisted output. Not proof of capture,
clock alignment, ownership, causality, or real Lab readiness.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import stat
import sys

from .recon_web import _utc
from .scenario_b_raw_workflow import SOURCES, prepare_raw_exports

FILENAMES = {"nginx": "nginx.log", "suricata": "eve.json", "auditd": "audit.log"}
DIRECTORIES = ("raw", "normalized", "reviewed", "labels", "reports")


def _private(path, *, directory):
    """Conservative POSIX ownership/mode check; not ACL or race protection."""
    if os.name != "posix":
        raise ValueError("POSIX private workspace required")
    info = path.lstat()
    correct = stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)
    required = 0o700 if directory else 0o400
    if (not correct or info.st_uid != os.geteuid()
            or info.st_mode & 0o077 or info.st_mode & required != required
            or (not directory and info.st_nlink != 1)):
        raise ValueError("private owned directory or regular export required")


def inspect_intake(run_dir, source_ids, *, auditd_host, start, end):
    """Check prepared input eligibility without deciding if an attack occurred.

    Inclusive UTC window applies to normalized timestamps, not all RAW records.
    Missing/empty sources and ingestion errors are attention conditions, not
    negative evidence. All files must be immutable and scoped by the Lab owner.
    """
    lo, hi = _utc(start), _utc(end)
    if lo >= hi:
        raise ValueError("invalid UTC scope")
    if set(source_ids) != set(SOURCES):
        raise ValueError("explicit three source identifiers required")
    values = [source_ids[s] for s in SOURCES] + [auditd_host]
    if (any(not isinstance(v, str) or not v.strip() or v != v.strip() for v in values)
            or len(set(values[:3])) != 3):
        raise ValueError("invalid source configuration")
    root = Path(run_dir)
    if not root.is_absolute():
        raise ValueError("absolute private workspace required")
    # Reject symlink components and any Git working tree ancestor.
    if root != root.resolve(strict=True):
        raise ValueError("canonical private workspace required")
    if any((p / ".git").exists() or (p / ".git").is_symlink()
           for p in (root, *root.parents)):
        raise ValueError("workspace must be outside Git")
    _private(root, directory=True)
    blockers = []
    for name in DIRECTORIES:
        try:
            _private(root / name, directory=True)
        except (OSError, ValueError):
            blockers.append({"check": "private_directory_required", "directory": name})
    paths = {s: root / "raw" / FILENAMES[s] for s in SOURCES}
    if not any(b["directory"] == "raw" for b in blockers):
        for source, path in paths.items():
            try:
                _private(path, directory=False)
            except (OSError, ValueError):
                blockers.append({"check": "private_regular_export_required", "source": source})
    counts = None
    if not blockers:
        prepared = prepare_raw_exports(paths, source_ids, auditd_host=auditd_host)
        counts = {}
        for source in SOURCES:
            events = [e for e in prepared["events"] if e["source_type"] == source]
            outside = sum(not lo <= _utc(e["timestamp"]) <= hi for e in events)
            counts[source] = dict(prepared["source_counts"][source],
                                  outside_declared_utc_window=outside)
            if counts[source]["errors"]:
                blockers.append({"check": "ingestion_errors", "source": source})
            if not events:
                blockers.append({"check": "no_normalized_observations", "source": source})
            if outside:
                blockers.append({"check": "normalized_events_outside_window", "source": source})
        observations = Counter((e["source_type"], e["event_action"]) for e in prepared["events"])
        coverage = {
            "nginx_http": observations["nginx", "http_request"],
            "suricata_http": observations["suricata", "http_request"],
            "suricata_flow": observations["suricata", "flow"],
            "auditd_process_exec": observations["auditd", "process_exec"],
        }
        for name, count in coverage.items():
            if not count:
                blockers.append({"check": "no_observation_of_expected_shape", "shape": name})
    else:
        coverage = None
    return {
        "schema_version": "1.0",
        "status": "needs_attention" if blockers else "ready_for_independent_review",
        "source_counts": counts,
        "observation_shape_counts": coverage,
        "blockers": blockers,
        "capture_completeness_verified": False,
        "clock_alignment_verified": False,
        "external_review_authenticated": False,
        "ground_truth_verified": False,
        "database_written": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read-only private RAW intake preflight")
    parser.add_argument("--run-dir", required=True, type=Path)
    for source in SOURCES:
        parser.add_argument("--" + source + "-source-id", required=True)
    parser.add_argument("--auditd-host", required=True)
    parser.add_argument("--start", required=True, help="Declared inclusive UTC start, Z")
    parser.add_argument("--end", required=True, help="Declared inclusive UTC end, Z")
    args = parser.parse_args(argv)
    try:
        result = inspect_intake(
            args.run_dir, {s: getattr(args, s + "_source_id") for s in SOURCES},
            auditd_host=args.auditd_host, start=args.start, end=args.end)
        print(json.dumps(result, sort_keys=True, allow_nan=False))
        return 0 if result["status"] == "ready_for_independent_review" else 3
    except (OSError, ValueError, TypeError, OverflowError, RecursionError):
        print("RAW intake preflight failed: invalid or unreadable private input.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
