"""Explicit insert-only persistence of a replay-verified complete Scenario B.

No schema creation, environment lookup, CLI write switch or API endpoint.
The caller chooses an authorized PostgreSQL engine and supplies the original
reviewed, normalized Events and review object. Review assertions are not
authenticated by this module. No existing records are overwritten or reused.
"""
from __future__ import annotations

from copy import deepcopy

from sqlalchemy.engine import Engine

from app.repositories.attack_path_repository import PostgresAttackPathRepository
from app.repositories.postgres import PostgresEventRepository
from app.repositories.result_repository import PostgresDetectionRepository, PostgresIncidentRepository

from .recon_web import _utc
from .scenario_b_runner import analyze_reviewed_run


def persist_new_scenario_b(engine: Engine, *, events, review, report) -> dict:
    """Recompute the entire report, then insert all nine tables atomically.

    Only a complete candidate is eligible. Any existing Event, Detection,
    Incident or Reason ID raises a database conflict and rolls back the
    transaction. There is intentionally no automatic retry, merge, upgrade
    or deduplication. Keep the original review and report separately in
    restricted storage; canonical binding is NOT persisted in PostgreSQL.
    """
    if engine.dialect.name != "postgresql":
        raise ValueError("PostgreSQL engine required")
    events, review, report = deepcopy((events, review, report))
    if not isinstance(report, dict) or report.get("status") != "candidate_preview":
        raise ValueError("complete Scenario B preview required")
    regenerated = analyze_reviewed_run(events, review, detected_at=_utc(report.get("detected_at")))
    if report != regenerated:
        raise ValueError("report differs from reviewed Run replay")
    bundle = regenerated["unpersisted_storage_handoff"]
    if bundle is None:
        raise ValueError("complete storage handoff required")
    incident = bundle["incident"]
    path = bundle["attack_path"]
    if path["incident_id"] != incident["incident_id"]:
        raise ValueError("Attack Path incident mismatch")

    events_repo = PostgresEventRepository(engine)
    detections_repo = PostgresDetectionRepository(engine)
    incidents_repo = PostgresIncidentRepository(engine)
    paths_repo = PostgresAttackPathRepository(engine)
    # Explicit transaction isolation overrides an engine-level AUTOCOMMIT
    # setting on this connection before any SQL or transaction starts.
    with engine.connect() as connection:
        connection = connection.execution_options(isolation_level="READ COMMITTED")
        with connection.begin():
            for event in sorted(events, key=lambda item: item["event_id"]):
                events_repo._save_on_connection(connection, event)
            for detection in regenerated["detections"]:
                detections_repo._save_on_connection(connection, detection)
            incidents_repo._save_on_connection(connection, incident)
            paths_repo._save_on_connection(connection, path["incident_id"],
                                           path["nodes"], path["edges"])
    return {
        "incident_id": incident["incident_id"],
        "event_count": len(events),
        "detection_count": len(regenerated["detections"]),
        "reason_count": len(incident["correlation_reasons"]),
        "node_count": len(path["nodes"]),
        "edge_count": len(path["edges"]),
        "database_written": True,
        "provenance_persisted": False,
    }
