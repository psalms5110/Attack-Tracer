"""CI-only RAW exports -> actual CLI entrypoints -> disposable DB -> browser expectation.

All review assertions and data are fabricated test fixtures, never Lab evidence.
Run after previous browser regressions; append only, no reset, no overwrite.
"""
from __future__ import annotations

import contextlib
from datetime import datetime
import io
import json
import os
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.engine import URL

from app.database import create_database_engine
from app.repositories.postgres import metadata, events_table, detections_table, incidents_table
from app.repositories.result_repository import PostgresIncidentRepository
from detection_engine.scenario_b_raw_workflow import main as raw_main
from detection_engine.scenario_b_persistence_workflow import main as persistence_main
from detection_engine.scenario_b_runner import _publish
from test_scenario_b_raw_workflow import ScenarioBRawWorkflowTests, STAMP

OUTPUT = "capstone-ci-raw-workflow-expectation.json"
URL_ENV = "CAPSTONE_CI_RAW_WORKFLOW_URL"


def _guard():
    required = {
        "GITHUB_ACTIONS": "true", "RUN_EPHEMERAL_PG_API_TESTS": "1",
        "DB_HOST": "127.0.0.1", "DB_PORT": "5432",
        "DB_NAME": "capstone_ci_ephemeral", "DB_USER": "capstone_ci",
    }
    if any(os.getenv(k) != v for k, v in required.items()):
        raise RuntimeError("Refusing RAW workflow test outside disposable CI PostgreSQL")
    root = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    path = root / OUTPUT
    if path.exists() or path.is_symlink() or URL_ENV in os.environ:
        raise RuntimeError("Unexpected existing CI workflow state")
    return path


def _call(entrypoint, args, expected_status, expected_code=0):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = entrypoint(args)
    if code != expected_code:
        raise RuntimeError("Unexpected synthetic workflow exit code: " + str(code))
    result = json.loads(out.getvalue())
    if result["status"] != expected_status:
        raise RuntimeError("Unexpected synthetic workflow status")
    return result


def _counts(engine):
    with engine.connect() as conn:
        return {t.name: conn.execute(select(func.count()).select_from(t)).scalar_one()
                for t in metadata.sorted_tables}


def seed():
    destination = _guard()
    engine = create_database_engine()
    fixture = ScenarioBRawWorkflowTests()
    try:
        baseline = _counts(engine)
        if tuple(baseline[k] for k in ("events", "detections", "incidents")) != (33, 7, 3):
            raise RuntimeError("Previous CI browser fixtures missing")
        old = PostgresIncidentRepository(engine).get_by_id("ci_browser_incident_01")
        if old is None:
            raise RuntimeError("Original browser candidate missing")
        fixture.setUp()
        root = fixture.root
        common = ["--auditd-host", fixture.host]
        for source in fixture.paths:
            common += ["--" + source, str(fixture.paths[source]),
                       "--" + source + "-source-id", fixture.ids[source]]
        prepared, review_path, package_path = (root / name for name in
                                               ("prepared.json", "review.json", "package.json"))
        _call(raw_main, ["prepare", *common, "--output", str(prepared)], "review_required")
        preparation = json.loads(prepared.read_text(encoding="utf-8"))
        if (len(preparation["events"]) != 8
                or preparation["source_counts"]["auditd"]["outside_projection"] != 1):
            raise RuntimeError("Unexpected RAW fixture projection")
        # The independent assertions are fabricated ONLY in this test fixture.
        review = fixture.review(preparation)
        _publish(review, review_path)
        raw_args = ["analyze", *common, "--prepared", str(prepared), "--review", str(review_path),
                    "--output", str(package_path), "--detected-at", STAMP.isoformat().replace("+00:00", "Z")]
        _call(raw_main, raw_args, "candidate_preview")
        package = json.loads(package_path.read_text(encoding="utf-8"))
        report = package["report"]
        bundle = report["unpersisted_storage_handoff"]
        incident, graph = bundle["incident"], bundle["attack_path"]
        if (report["detection_counts"] != {"DET-001": 1, "DET-002": 2, "DET-003": 1, "DET-004": 1}
                or (len(incident["event_ids"]), len(incident["detection_ids"]),
                    len(incident["correlation_reasons"])) != (7, 4, 3)
                or package["receipt"]["events_sha256"] != preparation["events_sha256"]
                or package["diagnostics"]["blockers"]):
            raise RuntimeError("Unexpected complete candidate contract")
        iid = incident["incident_id"]
        events = preparation["events"]
        eids = [e["event_id"] for e in events]
        dids = [d["detection_id"] for d in report["detections"]]
        with engine.connect() as conn:
            for col, ids in ((events_table.c.event_id, eids), (detections_table.c.detection_id, dids),
                             (incidents_table.c.incident_id, [iid])):
                if conn.execute(select(col).where(col.in_(ids))).first() is not None:
                    raise RuntimeError("RAW fixture identity collision")
        jsonl = root / "reviewed-events.jsonl"
        with jsonl.open("x", encoding="utf-8") as out:
            for event in events:
                out.write(json.dumps(event, ensure_ascii=False, allow_nan=False) + "\n")
        args = ["--events", str(jsonl), "--review", str(review_path), "--package", str(package_path)]
        _call(persistence_main, ["plan", *args], "ready_for_explicit_insert")
        if _counts(engine) != baseline:
            raise RuntimeError("Offline plan changed database")
        # Build the private URL from the guarded disposable CI environment.
        os.environ[URL_ENV] = URL.create(
            "postgresql+psycopg", username=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"], host=os.environ["DB_HOST"],
            port=int(os.environ["DB_PORT"]), database=os.environ["DB_NAME"],
        ).render_as_string(hide_password=False)
        target = ["--database-url-env", URL_ENV, "--expected-database", "capstone_ci_ephemeral"]
        _call(persistence_main, ["insert", *args, *target, "--confirm-insert"],
              "committed_and_readback_verified")
        after = _counts(engine)
        expected = {
            "events": 8, "detections": 5,
            "detection_events": sum(len(d["event_ids"]) for d in report["detections"]),
            "incidents": 1, "incident_events": 7, "incident_detections": 4,
            "correlation_reasons": 3,
            "correlation_reason_events": sum(len(r["event_ids"]) for r in incident["correlation_reasons"]),
            "incident_attack_paths": 1, "scenario_b_reason_bindings": 1,
        }
        if {k: after[k] - baseline[k] for k in after} != expected:
            raise RuntimeError("Unexpected RAW persistence table deltas")
        _call(persistence_main, ["verify", *args, *target], "readback_verified")
        if _counts(engine) != after or PostgresIncidentRepository(engine).get_by_id("ci_browser_incident_01") != old:
            raise RuntimeError("Readback changed existing state")
        # Pass only synthetic expected public response data to the browser.
        chronological = sorted((e for e in events if e["event_id"] in incident["event_ids"]),
                               key=lambda e: (datetime.fromisoformat(e["timestamp"].replace("Z", "+00:00")),
                                              e["event_id"]))
        timeline = [{"event_id": e["event_id"], "event_category": e["event_category"],
                     "observed_at": datetime.fromisoformat(e["timestamp"].replace("Z", "+00:00"))
                     .isoformat().replace("+00:00", "Z")} for e in chronological]
        _publish({"incident": incident, "graph": graph, "timeline": timeline,
                  "detection_ids": dids,
                  "total_detections": after["detections"], "total_incidents": after["incidents"]},
                 destination)
        print("PASS: synthetic RAW prepare/analyze, exact reviewed Events, plan/insert/verify and ten-table deltas")
    finally:
        os.environ.pop(URL_ENV, None)
        fixture.doCleanups()
        engine.dispose()


if __name__ == "__main__":
    seed()
