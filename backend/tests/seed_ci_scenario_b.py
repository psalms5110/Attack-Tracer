"""Append only missing synthetic Host/Outbound evidence to the disposable CI DB.

Run after the existing generated Recon-Web browser test. Never reset or
overwrite existing rows. This is a test fixture, not a production importer.
"""
from __future__ import annotations

import os
from datetime import datetime

from sqlalchemy import func, select

from app.database import create_database_engine
from app.repositories.postgres import (
    PostgresEventRepository, events_table, detections_table, incidents_table,
    correlation_reasons_table, incident_attack_paths_table,
)
from app.repositories.result_repository import (
    PostgresDetectionRepository, PostgresIncidentRepository,
)
from app.repositories.attack_path_repository import PostgresAttackPathRepository
from detection_engine.scenario_b import reconstruct_scenario_b
from detection_engine.scenario_b_storage import (
    prepare_scenario_b_storage, verify_loaded_scenario_b_storage,
)
from detection_engine.provenance_roundtrip import verify_loaded_incident_provenance
from detection_engine.attack_path import build_attack_path
from detection_engine.incident_integration import reconstruct_recon_web_incident
from detection_engine.recon_web import correlate_recon_web
from test_scenario_b import ScenarioBTests


def seed():
    required = {
        "GITHUB_ACTIONS": "true", "RUN_EPHEMERAL_PG_API_TESTS": "1",
        "DB_HOST": "127.0.0.1", "DB_PORT": "5432",
        "DB_NAME": "capstone_ci_ephemeral", "DB_USER": "capstone_ci",
    }
    if any(os.getenv(key) != value for key, value in required.items()):
        raise RuntimeError("Refusing to seed outside disposable CI PostgreSQL")
    engine = create_database_engine()
    try:
        def check_counts(expected):
            tables = (events_table, detections_table, incidents_table,
                      correlation_reasons_table, incident_attack_paths_table)
            with engine.connect() as conn:
                actual = tuple(conn.execute(select(func.count()).select_from(t)).scalar_one()
                               for t in tables)
            if actual != expected:
                raise RuntimeError("Unexpected disposable Scenario B fixture state")

        check_counts((31, 5, 2, 3, 2))
        events = PostgresEventRepository(engine)
        detections = PostgresDetectionRepository(engine)
        incidents = PostgresIncidentRepository(engine)
        paths = PostgresAttackPathRepository(engine)
        if (incidents.get_by_id("ci_browser_incident_01") is None
                or paths.get_by_incident_id("ci_browser_incident_01") is None):
            raise RuntimeError("Missing original browser fixture")

        sample = ScenarioBTests()
        sample.setUp()
        inputs = sample.inputs(http_candidate=sample.http)
        common = dict(events=sample.events, detections=sample.detections,
                      verified_run=sample.manifest)
        rw, = correlate_recon_web(**common)
        partial = reconstruct_recon_web_incident(rw, **common, http_candidate=sample.http)
        pid = partial["incident"]["incident_id"]
        partial_before = incidents.get_by_id(pid)
        partial_path_before = paths.get_by_incident_id(pid)
        if partial_before is None or not verify_loaded_incident_provenance(
                partial_before, partial["unpersisted_provenance_record"]):
            raise RuntimeError("Existing partial candidate differs")
        if partial_path_before != build_attack_path(
                partial["incident"], **common,
                provenance_records=[partial["unpersisted_provenance_record"]]):
            raise RuntimeError("Existing partial graph differs")
        shared_events = set(partial["incident"]["event_ids"])
        shared_dets = set(partial["incident"]["detection_ids"])
        new_events = [e for e in sample.events if e["event_id"] not in shared_events]
        new_dets = [d for d in sample.detections if d["detection_id"] not in shared_dets]
        if (len(shared_events), len(shared_dets), len(new_events), len(new_dets)) != (6, 3, 2, 2):
            raise RuntimeError("Unexpected shared evidence membership")
        for event in sample.events:
            if event["event_id"] in shared_events and events.get_by_id(event["event_id"]) != event:
                raise RuntimeError("Stored shared Event differs")
        for det in sample.detections:
            if det["detection_id"] not in shared_dets:
                continue
            expected = dict(det, event_ids=sorted(det["event_ids"]))
            # Producer always emits six fractional digits; Repository uses
            # datetime.isoformat() and omits a zero fractional part.
            expected["detected_at"] = datetime.fromisoformat(
                det["detected_at"].replace("Z", "+00:00")
            ).isoformat().replace("+00:00", "Z")
            stored = detections.get_by_id(det["detection_id"])
            if stored != expected:
                # Report only differing field names, not evidence values.
                fields = sorted(set(expected) | set(stored or {}))
                changed = [k for k in fields if (stored or {}).get(k) != expected.get(k)
                           or k not in (stored or {}) or k not in expected]
                raise RuntimeError("Stored shared Detection differs: " + ", ".join(changed))

        preview = reconstruct_scenario_b(**inputs)
        if preview is None:
            raise RuntimeError("Missing full Scenario B preview")
        bundle = prepare_scenario_b_storage(preview, **inputs)
        full, graph = bundle["incident"], bundle["attack_path"]
        iid = full["incident_id"]
        reason_ids = [reason["reason_id"] for reason in full["correlation_reasons"]]
        if (len(full["event_ids"]), len(full["detection_ids"]), len(reason_ids),
                len(graph["nodes"]), len(graph["edges"])) != (8, 5, 4, 9, 11):
            raise RuntimeError("Unexpected full Scenario B graph")
        with engine.connect() as conn:
            for column, ids in (
                (events_table.c.event_id, [e["event_id"] for e in new_events]),
                (detections_table.c.detection_id, [d["detection_id"] for d in new_dets]),
                (incidents_table.c.incident_id, [iid]),
                (correlation_reasons_table.c.reason_id, reason_ids),
                (incident_attack_paths_table.c.incident_id, [iid]),
            ):
                if conn.execute(select(column).where(column.in_(ids))).first() is not None:
                    raise RuntimeError("Scenario B fixture ID already exists")
        for event in new_events:
            events.save(event)
        for det in new_dets:
            detections.save(det)
        incidents.save(full)
        paths.save(iid, graph["nodes"], graph["edges"])
        if not verify_loaded_scenario_b_storage(
                incidents.get_by_id(iid), paths.get_by_incident_id(iid),
                bundle=bundle, preview=preview, **inputs):
            raise RuntimeError("Full Scenario B storage differs from producer")
        if (incidents.get_by_id(pid) != partial_before
                or paths.get_by_incident_id(pid) != partial_path_before):
            raise RuntimeError("Existing partial candidate changed")
        check_counts((33, 7, 3, 7, 3))
        print("Appended full synthetic Scenario B: 2 new Events, 2 new Detections, 1 new Incident")
    finally:
        engine.dispose()


if __name__ == "__main__":
    seed()
