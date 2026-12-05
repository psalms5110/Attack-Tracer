"""Private single-Run CLI for the optional mapping workflow.

No automatic review, evidence generation, collection, migration, or retry.
Use an approved immutable POSIX workspace outside Git and an isolated DB.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError

from .scenario_b_lab_intake import DIRECTORIES, FILENAMES, _private
from .scenario_b_raw_workflow import SOURCES, prepare_raw_exports
from .mapping_review_bridge import LIMIT, prepare_mapping_review, analyze_mapping_reviewed_run
from .mapping_persistence_workflow import (
    plan_mapping_storage, insert_mapping_storage, verify_mapping_storage,
)
from .scenario_b_persistence_workflow import _database_url, _check_database
from .scenario_b_runner import _strict_json, _publish
from .scenario_b_replay import _canonical
from .recon_web import _utc
from .host import ServiceIdentity
from .outbound import ReviewedOutboundEndpoint

JSON_LIMIT = 32 * 1024 * 1024
CONFIG_FIELDS = {"schema_version", "source_ids", "auditd_host",
                 "identity", "endpoint", "mapping_mode"}
MODES = ("prepare", "preview", "analyze", "replay", "plan", "insert", "verify")


def _read_private(path):
    _private(path, directory=False)
    with path.open("rb") as stream:
        raw = stream.read(JSON_LIMIT + 1)
    if not 0 < len(raw) <= JSON_LIMIT:
        raise ValueError("Bounded JSON object required")
    result = _strict_json(raw.decode("utf-8"))
    if not isinstance(result, dict):
        raise ValueError("Expected JSON object")
    return result


def _workspace(root):
    if not root.is_absolute() or root != root.resolve(strict=True):
        raise ValueError("Canonical absolute workspace required")
    if any((p / ".git").exists() or (p / ".git").is_symlink()
           for p in (root, *root.parents)):
        raise ValueError("Workspace must be outside Git")
    _private(root, directory=True)
    for name in DIRECTORIES:
        _private(root / name, directory=True)
    paths = {s: root / "raw" / FILENAMES[s] for s in SOURCES}
    for path in paths.values():
        _private(path, directory=False)
        if not 0 < path.stat().st_size <= LIMIT:
            raise ValueError("Bounded nonempty RAW required")
    config = _read_private(root / "reviewed" / "mapping-config.json")
    if (set(config) != CONFIG_FIELDS or config["schema_version"] != "1.0"
            or config["mapping_mode"] not in ("same_process", "direct_child")
            or not isinstance(config["source_ids"], dict)
            or set(config["source_ids"]) != set(SOURCES)
            or not isinstance(config["identity"], dict)
            or not isinstance(config["endpoint"], dict)):
        raise ValueError("Explicit mapping configuration required")
    ids = config["source_ids"]
    values = [ids[s] for s in SOURCES] + [config["auditd_host"]]
    if (any(not isinstance(v, str) or not v.strip() or v != v.strip() for v in values)
            or len(set(values[:3])) != 3):
        raise ValueError("Invalid source configuration")
    service = ServiceIdentity(**config["identity"])
    endpoint = ReviewedOutboundEndpoint(**config["endpoint"])
    if (service.source_id != ids["auditd"] or service.host != config["auditd_host"]
            or endpoint.source_id != ids["suricata"]):
        raise ValueError("Mapping policy differs from source configuration")
    return paths, config


def _inputs(root, config, mode):
    reviewed = root / "reviewed"
    reports = root / "reports"
    lineage = reviewed / "lineage-evidence.json"
    if config["mapping_mode"] == "same_process" and (lineage.exists() or lineage.is_symlink()):
        raise ValueError("Unexpected lineage evidence in same-process mode")
    result = dict(auditd_host=config["auditd_host"],
                  prepared=_read_private(root / "normalized" / "prepared.json"),
                  process_evidence=_read_private(reviewed / "process-evidence.json"),
                  flow_evidence=_read_private(reviewed / "flow-evidence.json"),
                  lineage_evidence=_read_private(lineage) if config["mapping_mode"] == "direct_child" else None)
    if mode != "preview":
        result.update(preview=_read_private(reports / "mapping-preview.json"),
                      review=_read_private(reviewed / "review.json"),
                      approval=_read_private(reviewed / "approval.json"))
        if any(_canonical(result["review"].get(k)) != _canonical(config[k])
               for k in ("identity", "endpoint")):
            raise ValueError("Independent review differs from configured policy")
    if mode in ("replay", "plan", "insert", "verify"):
        result["mapping_result"] = _read_private(reports / "mapping-result.json")
    return result


def _publish_private(value, path):
    # Match the input bound, including the trailing newline in _publish.
    if len(_canonical(value)) + 1 > JSON_LIMIT:
        raise ValueError("Private output too large")
    # _publish uses a different whitespace policy; bound its actual serialization.
    if len(json.dumps(value, ensure_ascii=False, sort_keys=True,
                      allow_nan=False).encode("utf-8")) + 1 > JSON_LIMIT:
        raise ValueError("Private output too large")
    _publish(value, path)


def _analyze_summary(result, preview, *, replayed=False):
    report = result["workflow"]["report"]
    blocked = bool(preview["blockers"]) or report["status"] != "candidate_preview"
    return dict(status="needs_attention" if blocked else "candidate_preview",
                analysis_status=report["status"], detection_counts=report["detection_counts"],
                pair_count=len(preview["pairs"]), blocker_count=sum(preview["blockers"].values()),
                mapping_result_replayed=replayed, external_review_authenticated=False,
                database_written=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Private single-Run mapping workflow")
    parser.add_argument("mode", choices=MODES)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--detected-at", help="Initial analyze only; UTC Z")
    parser.add_argument("--database-url-env")
    parser.add_argument("--expected-database")
    parser.add_argument("--confirm-insert", action="store_true")
    args = parser.parse_args(argv)
    engine = None
    phase = "preflight"
    try:
        mode = args.mode
        if args.detected_at is not None and mode != "analyze":
            raise ValueError("Timestamp only valid for initial analysis")
        if mode not in ("insert", "verify"):
            if args.database_url_env or args.expected_database or args.confirm_insert:
                raise ValueError("Offline mode")
        elif (not args.database_url_env or not args.expected_database
              or args.confirm_insert != (mode == "insert")):
            raise ValueError("Explicit destination and mode confirmation required")
        root = args.run_dir
        paths, config = _workspace(root)
        ids = config["source_ids"]
        if mode == "prepare":
            result = prepare_raw_exports(paths, ids, auditd_host=config["auditd_host"])
            _publish_private(result, root / "normalized" / "prepared.json")
            summary = dict(status=result["status"], source_counts=result["source_counts"],
                           database_written=False)
            attention = result["status"] == "ingestion_errors"
        else:
            inputs = _inputs(root, config, mode)
            if mode == "preview":
                result = prepare_mapping_review(paths, ids, **inputs,
                                                identity=config["identity"], endpoint=config["endpoint"])
                _publish_private(result, root / "reports" / "mapping-preview.json")
                attention = bool(result["blockers"]) or not result["pairs"]
                summary = dict(status="needs_attention" if attention else "review_required",
                               pair_count=len(result["pairs"]),
                               blocker_count=sum(result["blockers"].values()),
                               review_created=False, database_written=False)
            elif mode in ("analyze", "replay"):
                previous = inputs.pop("mapping_result", None)
                if mode == "replay":
                    stamp = previous["workflow"]["report"]["detected_at"]
                else:
                    stamp = args.detected_at
                result = analyze_mapping_reviewed_run(
                    paths, ids, **inputs, detected_at=_utc(stamp) if stamp is not None else None)
                if mode == "replay":
                    if _canonical(previous) != _canonical(result):
                        raise ValueError("Mapping result differs from replay")
                else:
                    _publish_private(result, root / "reports" / "mapping-result.json")
                summary = _analyze_summary(result, inputs["preview"], replayed=mode == "replay")
                attention = summary["status"] == "needs_attention"
            else:
                # Reject bad evidence before constructing even a local engine.
                summary = plan_mapping_storage(paths, ids, **inputs)
                attention = False
                if mode != "plan":
                    engine = create_engine(_database_url(args.database_url_env, args.expected_database),
                                           hide_parameters=True, connect_args={"connect_timeout": 5})
                    _check_database(engine, args.expected_database)
                    db_inputs = dict(paths=paths, source_ids=ids, **inputs)
                    if mode == "insert":
                        phase = "insert_attempt"
                        summary = insert_mapping_storage(engine, **db_inputs)
                        phase = "post_commit_readback"
                        verify_mapping_storage(engine, **db_inputs)
                        summary.update(status="committed_and_readback_verified",
                                       incident_path_binding_verified=True)
                    else:
                        summary = verify_mapping_storage(engine, **db_inputs)
        print(json.dumps(summary, sort_keys=True, allow_nan=False))
        return 5 if attention else 0
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError,
            RecursionError, SQLAlchemyError):
        if phase == "post_commit_readback":
            print("Insert committed; readback failed. Do not retry insert; investigate and verify.",
                  file=sys.stderr)
            return 3
        if phase == "insert_attempt":
            print("Insert failed or commit outcome uncertain. Verify before any retry.", file=sys.stderr)
            return 4
        print("Mapping workflow failed: invalid private input, existing output or destination/readback.",
              file=sys.stderr)
        return 2
    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
