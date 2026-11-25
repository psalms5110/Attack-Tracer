"""Explicit local PostgreSQL handoff of a replay-verified workflow package."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError

from app.repositories.attack_path_repository import PostgresAttackPathRepository
from app.repositories.result_repository import PostgresIncidentRepository
from .host import ServiceIdentity
from .outbound import ReviewedOutboundEndpoint
from .scenario_b_persistence import persist_new_scenario_b, verify_persisted_scenario_b_binding
from .scenario_b_storage import verify_loaded_scenario_b_storage
from .scenario_b_runner import _strict_json
from .scenario_b_workflow import build_run_package, _read_object


def verified_handoff(events, review, package):
    """Recompute preserved report/receipt before any database interaction.

    Evaluation and earlier diagnostic sections are not authorization.
    The caller must independently approve the evidence and destination.
    """
    verified = build_run_package(events, review, previous=package)
    report = verified["report"]
    if report["status"] != "candidate_preview" or report["unpersisted_storage_handoff"] is None:
        raise ValueError("complete candidate required")
    return report


def _summary(report):
    bundle = report["unpersisted_storage_handoff"]
    return {
        "event_count": report["event_count"],
        "detection_count": len(report["detections"]),
        "reason_count": len(bundle["incident"]["correlation_reasons"]),
        "node_count": len(bundle["attack_path"]["nodes"]),
        "edge_count": len(bundle["attack_path"]["edges"]),
        "replay_verified": True,
        "external_review_authenticated": False,
    }


def verify_workflow_storage(engine, *, events, review, package):
    """Read back initial Incident, graph and private binding; never write.

    Separate repository reads, not one consistent database snapshot. Requires
    no concurrent edits and is not a full Event/Detection row audit.
    """
    report = verified_handoff(events, review, package)
    if engine.dialect.name != "postgresql":
        raise ValueError("PostgreSQL engine required")
    bundle = report["unpersisted_storage_handoff"]
    iid = bundle["incident"]["incident_id"]
    incident = PostgresIncidentRepository(engine).get_by_id(iid)
    path = PostgresAttackPathRepository(engine).get_by_incident_id(iid)
    verify_loaded_scenario_b_storage(
        incident, path, bundle=bundle, preview=report["canonical_preview"],
        events=events, detections=report["detections"],
        identity=ServiceIdentity(**review["identity"]),
        endpoint=ReviewedOutboundEndpoint(**review["endpoint"]),
        verified_run=review["verified_run"], web_host_links=review["web_host_links"],
        host_outbound_links=review["host_outbound_links"], http_candidate=review.get("http_candidate"),
    )
    verify_persisted_scenario_b_binding(engine, events=events, review=review, report=report)
    return dict(_summary(report), status="readback_verified", database_written=False,
                incident_path_binding_verified=True)


def insert_workflow_storage(engine, *, events, review, package):
    """Insert only. The caller must perform readback separately after commit."""
    report = verified_handoff(events, review, package)
    receipt = persist_new_scenario_b(engine, events=events, review=review, report=report)
    return dict(_summary(report), status="committed", database_written=True,
                provenance_persisted=receipt["provenance_persisted"])


def _database_url(env_name, expected_database):
    """No implicit connection config or URL query overrides; local targets only."""
    value = os.environ.get(env_name)
    if not value or not expected_database:
        raise ValueError("explicit database environment and name required")
    url = make_url(value)
    if (url.drivername != "postgresql+psycopg" or url.host != "127.0.0.1"
            or url.port is None or not url.username or not url.password
            or url.database != expected_database or url.query):
        raise ValueError("unexpected database destination")
    return url


def _check_database(engine, expected_database):
    with engine.connect() as connection:
        if connection.execute(text("SELECT current_database()")).scalar_one() != expected_database:
            raise ValueError("connected database differs from approved destination")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Explicit local Scenario B persistence workflow")
    parser.add_argument("mode", choices=("plan", "insert", "verify"))
    parser.add_argument("--events", type=Path, action="append", required=True)
    parser.add_argument("--review", type=Path, required=True)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--database-url-env", help="Name of environment variable containing private URL")
    parser.add_argument("--expected-database", help="Explicit independently approved database name")
    parser.add_argument("--confirm-insert", action="store_true", help="Authorize new records only")
    args = parser.parse_args(argv)
    engine = None
    phase = "preflight"
    try:
        if args.mode == "plan":
            if args.database_url_env or args.expected_database or args.confirm_insert:
                raise ValueError("plan is offline")
        elif (not args.database_url_env or not args.expected_database
              or args.confirm_insert != (args.mode == "insert")):
            raise ValueError("explicit destination and mode confirmation required")
        events = []
        for path in args.events:
            with path.open(encoding="utf-8") as stream:
                for line in stream:
                    if line.strip():
                        item = _strict_json(line)
                        if not isinstance(item, dict):
                            raise ValueError("expected Event object")
                        events.append(item)
        review, package = _read_object(args.review), _read_object(args.package)
        report = verified_handoff(events, review, package)
        if args.mode == "plan":
            result = dict(_summary(report), status="ready_for_explicit_insert",
                          database_written=False, incident_path_binding_verified=False)
        else:
            engine = create_engine(_database_url(args.database_url_env, args.expected_database),
                                   hide_parameters=True, connect_args={"connect_timeout": 5})
            _check_database(engine, args.expected_database)
            inputs = dict(events=events, review=review, package=package)
            if args.mode == "insert":
                phase = "insert_attempt"
                result = insert_workflow_storage(engine, **inputs)
                phase = "post_commit_readback"
                verify_workflow_storage(engine, **inputs)
                result.update(status="committed_and_readback_verified",
                              incident_path_binding_verified=True)
            else:
                result = verify_workflow_storage(engine, **inputs)
        print(json.dumps(result, sort_keys=True, allow_nan=False))
        return 0
    except (OSError, ValueError, TypeError, OverflowError, RecursionError, SQLAlchemyError):
        if phase == "post_commit_readback":
            print("Insert committed; readback failed. Do not retry insert; investigate and verify.",
                  file=sys.stderr)
            return 3
        if phase == "insert_attempt":
            print("Insert failed or commit outcome uncertain. Verify before any retry.", file=sys.stderr)
            return 4
        print("Persistence workflow failed: invalid input, destination or readback.", file=sys.stderr)
        return 2
    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
