"""Append a generated synthetic graph after the existing browser regressions.

Only the already seeded, disposable CI PostgreSQL service is permitted.
No protected Lab evidence, cleanup, reset, or production write.
"""
from __future__ import annotations

import os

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
from detection_engine.attack_path import build_attack_path
from test_incident_integration import IncidentPathIntegrationTests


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
        # Run only AFTER the existing fixed-count browser fixtures and tests.
        with engine.connect() as conn:
            for table, expected in (
                (events_table, 25), (detections_table, 2),
                (incidents_table, 1), (correlation_reasons_table, 1),
                (incident_attack_paths_table, 1),
            ):
                if conn.execute(select(func.count()).select_from(table)).scalar_one() != expected:
                    raise RuntimeError("Unexpected disposable browser fixture state")
        incidents = PostgresIncidentRepository(engine)
        paths = PostgresAttackPathRepository(engine)
        if (incidents.get_by_id("ci_browser_incident_01") is None
                or paths.get_by_incident_id("ci_browser_incident_01") is None):
            raise RuntimeError("Missing expected browser fixture")

        fixture = IncidentPathIntegrationTests(
            "test_combined_candidate_contains_six_events_three_detections_two_reasons"
        )
        fixture.setUp()
        generated = fixture.build()
        incident = generated["incident"]
        path = build_attack_path(
            incident, events=fixture.events, detections=fixture.detections,
            provenance_records=[generated["unpersisted_provenance_record"]],
            verified_run=fixture.manifest,
        )
        if path is None or len(path["nodes"]) != 5 or len(path["edges"]) != 6:
            raise RuntimeError("Unexpected generated graph")
        events = PostgresEventRepository(engine)
        detections = PostgresDetectionRepository(engine)
        with engine.connect() as conn:
            for column, ids in (
                (events_table.c.event_id, incident["event_ids"]),
                (detections_table.c.detection_id, incident["detection_ids"]),
                (incidents_table.c.incident_id, [incident["incident_id"]]),
                (correlation_reasons_table.c.reason_id,
                 [reason["reason_id"] for reason in incident["correlation_reasons"]]),
            ):
                if conn.execute(select(column).where(column.in_(ids))).first() is not None:
                    raise RuntimeError("Generated fixture ID already exists")
        for event in fixture.events:
            events.save(event)
        for detection in fixture.detections:
            detections.save(detection)
        incidents.save(incident)
        paths.save(incident["incident_id"], path["nodes"], path["edges"])
        if paths.get_by_incident_id(incident["incident_id"]) != path:
            raise RuntimeError("Generated graph storage differs from builder")
        print("Appended generated synthetic candidate and graph (6 Events, 3 Detections, 5 nodes, 6 edges)")
    finally:
        # CI destroys its isolated service; never delete or reset tables.
        engine.dispose()


if __name__ == "__main__":
    seed()
