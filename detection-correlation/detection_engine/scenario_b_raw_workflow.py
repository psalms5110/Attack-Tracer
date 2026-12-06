"""Two-step bridge from pre-scoped RAW exports to the reviewed offline workflow."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import stat
import sys

from app.ingestion.auditd import ingest_auditd_file
from app.ingestion.pipeline import ingest_nginx_file, ingest_suricata_file
from .scenario_b_runner import _publish, _validator, _validate
from .scenario_b_replay import _canonical, _digest
from .scenario_b_workflow import build_run_package, _read_object
from .recon_web import _utc
from .identity_text import valid_identity_text

SOURCES = ("nginx", "suricata", "auditd")


def _file_digest(path):
    """Hash a regular, caller-approved immutable export; not source authentication."""
    if not stat.S_ISREG(path.stat().st_mode):
        raise ValueError("regular export required")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _file_stamp(path):
    info = path.stat()
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("regular export required")
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns,
            info.st_ctime_ns, info.st_mode, info.st_uid, info.st_nlink)


def prepare_raw_exports(paths, source_ids, *, auditd_host):
    """Preserve all normalized observations and aggregate ingestion limitations.

    No review assertions, detections, ground truth or database operations.
    Hash and file metadata before/after ingestion detect ordinary changes,
    including same-byte inode replacement, not adversarial races.
    Use only stable, immutable, single-Run exports from approved private storage.
    """
    if set(paths) != set(SOURCES) or set(source_ids) != set(SOURCES):
        raise ValueError("three explicit sources required")
    values = [source_ids[source] for source in SOURCES] + [auditd_host]
    if any(not valid_identity_text(v) for v in values):
        raise ValueError("explicit trimmed source IDs and host required")
    if len(set(values[:3])) != 3:
        raise ValueError("source IDs must be distinct")
    files = {source: Path(paths[source]).resolve(strict=True) for source in SOURCES}
    stamps = {source: _file_stamp(path) for source, path in files.items()}
    identities = [stamp[:2] for stamp in stamps.values()]
    if len(set(identities)) != 3:
        raise ValueError("distinct source exports required")
    before = {source: _file_digest(files[source]) for source in SOURCES}
    reports = {
        "nginx": ingest_nginx_file(files["nginx"], source_id=source_ids["nginx"]),
        "suricata": ingest_suricata_file(files["suricata"], source_id=source_ids["suricata"]),
        "auditd": ingest_auditd_file(files["auditd"], source_id=source_ids["auditd"], host=auditd_host),
    }
    if (before != {source: _file_digest(files[source]) for source in SOURCES}
            or stamps != {source: _file_stamp(path) for source, path in files.items()}):
        raise ValueError("raw export changed during ingestion")
    events, counts, seen = [], {}, set()
    validator = _validator("common-event")
    for source in SOURCES:
        report = reports[source]
        counts[source] = {
            "normalized": len(report.events),
            "errors": len(report.errors),
            "outside_projection": report.skipped_records if source == "auditd" else 0,
            "error_types": {},
        }
        for error in report.errors:
            error_types = counts[source]["error_types"]
            error_types[error.error_type] = error_types.get(error.error_type, 0) + 1
        for event in report.events:
            _validate(validator, event)
            _utc(event["timestamp"])
            if (event["source_type"] != source
                    or event["raw_ref"]["source_id"] != source_ids[source]
                    or event["event_id"] in seen):
                raise ValueError("invalid normalized source or duplicate Event")
            seen.add(event["event_id"])
            events.append(event)
    events.sort(key=lambda event: event["event_id"])
    return {
        "schema_version": "1.0",
        "status": "ingestion_errors" if any(c["errors"] for c in counts.values()) else "review_required",
        "source_ids": dict(source_ids),
        "auditd_host": auditd_host,
        "raw_sha256": before,
        "source_counts": counts,
        "events_sha256": _digest(events),
        "events": events,
        "capture_completeness_verified": False,
        "external_review_authenticated": False,
        "database_written": False,
    }


def analyze_raw_exports(paths, source_ids, *, auditd_host, prepared, review, detected_at=None):
    """Re-ingest, compare with a preserved package, then invoke the existing workflow.

    Only complete normalized membership of pre-scoped exports is accepted.
    Manual subset selection and normalization error waivers are outside scope.
    """
    current = prepare_raw_exports(paths, source_ids, auditd_host=auditd_host)
    if not isinstance(prepared, dict) or _canonical(current) != _canonical(prepared):
        raise ValueError("prepared package differs from current raw ingestion")
    if current["status"] != "review_required":
        raise ValueError("ingestion errors block analysis")
    if not isinstance(review, dict):
        raise ValueError("independent review required")
    identity, endpoint = review.get("identity"), review.get("endpoint")
    if (not isinstance(identity, dict) or not isinstance(endpoint, dict)
            or identity.get("source_id") != source_ids["auditd"]
            or identity.get("host") != auditd_host
            or endpoint.get("source_id") != source_ids["suricata"]):
        raise ValueError("review configuration differs from prepared sources")
    # The existing runner validates exact reviewed Run membership and link snapshots.
    return build_run_package(current["events"], review, detected_at=detected_at)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Prepare and review immutable RAW exports before analysis")
    parser.add_argument("mode", choices=("prepare", "analyze"))
    for source in SOURCES:
        parser.add_argument("--" + source, type=Path, required=True)
        parser.add_argument("--" + source + "-source-id", required=True)
    parser.add_argument("--auditd-host", required=True)
    parser.add_argument("--prepared", type=Path)
    parser.add_argument("--review", type=Path)
    parser.add_argument("--detected-at")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        paths = {source: getattr(args, source) for source in SOURCES}
        source_ids = {source: getattr(args, source + "_source_id") for source in SOURCES}
        options = dict(auditd_host=args.auditd_host)
        if args.mode == "prepare":
            if any(value is not None for value in (args.prepared, args.review, args.detected_at)):
                raise ValueError("prepare cannot accept review or analysis arguments")
            result = prepare_raw_exports(paths, source_ids, **options)
            summary = {"status": result["status"], "source_counts": result["source_counts"]}
        else:
            if args.prepared is None or args.review is None:
                raise ValueError("preserved prepare package and independent review required")
            result = analyze_raw_exports(paths, source_ids, **options,
                                         prepared=_read_object(args.prepared), review=_read_object(args.review),
                                         detected_at=_utc(args.detected_at) if args.detected_at is not None else None)
            summary = {"status": result["report"]["status"],
                       "detection_counts": result["report"]["detection_counts"],
                       "blockers": result["diagnostics"]["blockers"]}
        summary["database_written"] = False
        text = json.dumps(summary, sort_keys=True, allow_nan=False)
        _publish(result, args.output)
    except (OSError, ValueError, TypeError, OverflowError, RecursionError):
        print("RAW workflow failed: unreadable, invalid, inconsistent or existing output.", file=sys.stderr)
        return 2
    print(text)
    # Preserve a private preparation report even when errors prevent analysis.
    return 3 if args.mode == "prepare" and result["status"] == "ingestion_errors" else 0


if __name__ == "__main__":
    raise SystemExit(main())
