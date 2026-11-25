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
from app.repositories.scenario_b_provenance_repository import PostgresScenarioBProvenanceRepository
from app.repositories.result_repository import PostgresDetectionRepository, PostgresIncidentRepository

from .recon_web import _utc
from .scenario_b_runner import analyze_reviewed_run


def _replay_complete_report(events, review, report):
    """Reject incomplete or changed reports before database access."""
    if not isinstance(report, dict) or report.get("status") != "candidate_preview":
        raise ValueError("complete Scenario B preview required")
    regenerated = analyze_reviewed_run(events, review, detected_at=_utc(report.get("detected_at")))
    if report != regenerated:
        raise ValueError("report differs from reviewed Run replay")
    return regenerated


def persist_new_scenario_b(engine: Engine, *, events, review, report) -> dict:
    """Recompute the entire report, then insert all ten tables atomically.

    Only a complete candidate is eligible. Any existing Event, Detection,
    Incident or Reason ID raises a database conflict and rolls back the
    transaction. There is intentionally no automatic retry, merge, upgrade
    or deduplication. Keep the original review and report separately in
    restricted storage; only the generated canonical binding is persisted in PostgreSQL.
    """
    if engine.dialect.name != "postgresql":
        raise ValueError("PostgreSQL engine required")
    events, review, report = deepcopy((events, review, report))
    regenerated = _replay_complete_report(events, review, report)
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
            PostgresScenarioBProvenanceRepository._insert_on_connection(
                connection, bundle["unpersisted_reason_binding"])
    return {
        "incident_id": incident["incident_id"],
        "event_count": len(events),
        "detection_count": len(regenerated["detections"]),
        "reason_count": len(incident["correlation_reasons"]),
        "node_count": len(path["nodes"]),
        "edge_count": len(path["edges"]),
        "database_written": True,
        "provenance_persisted": True,
    }

def verify_persisted_scenario_b_binding(engine: Engine, *, events, review, report) -> bool:
    """Compare the private stored binding with an independent complete replay.

    This is a binding readback check, not authentication or verification of
    later edits to Incident/graph rows. Use the existing initial readback
    verifier separately for Incident and Attack Path.
    """
    if engine.dialect.name != "postgresql":
        raise ValueError("PostgreSQL engine required")
    events, review, report = deepcopy((events, review, report))
    expected = _replay_complete_report(events, review, report)[
        "unpersisted_storage_handoff"]["unpersisted_reason_binding"]
    actual = PostgresScenarioBProvenanceRepository(engine).get_by_incident_id(
        expected["incident_id"])
    if actual != expected:
        raise ValueError("stored Scenario B binding differs from replay")
    return True
