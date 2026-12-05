"""Initialize a fresh synthetic-only Compose DB; never invoke CI seed guards.

No CLI input, external data, cleanup, overwrite, or shared DB access.
The reviewed assertions come from fabricated test fixtures, not Lab evidence.
"""
import os
from sqlalchemy import inspect, select, func, text

from app.database import create_database_engine
from app.repositories.postgres import metadata, events_table, detections_table, incidents_table
from app.repositories.result_repository import PostgresIncidentRepository
from app.repositories.attack_path_repository import PostgresAttackPathRepository
from detection_engine.scenario_b_persistence import (
    persist_new_scenario_b, verify_persisted_scenario_b_binding,
)
from detection_engine.scenario_b_storage import verify_loaded_scenario_b_storage
from test_scenario_b_runner import ScenarioBRunnerTests


def seed():
    required = {
        "CAPSTONE_LOCAL_DEMO": "1",
        "DB_HOST": "db",
        "DB_PORT": "5432",
        "DB_NAME": "capstone_demo_disposable",
        "DB_USER": "capstone_demo",
        "DB_PASSWORD": "capstone_demo_fixture_only",
    }
    if any(os.environ.get(k) != v for k, v in required.items()):
        raise RuntimeError("Refusing to initialize outside the dedicated Compose demo")
    engine = create_database_engine()
    try:
        with engine.connect() as conn:
            target = conn.execute(text("SELECT current_database(), current_user")).one()
            if tuple(target) != ("capstone_demo_disposable", "capstone_demo"):
                raise RuntimeError("Unexpected demo database identity")
        if inspect(engine).get_table_names(schema="public"):
            raise RuntimeError("Demo schema is not empty; stop and recreate the disposable stack")
        fixture = ScenarioBRunnerTests()
        fixture.setUp()
        report = fixture.run_preview()
        if report["status"] != "candidate_preview":
            raise RuntimeError("Expected a complete synthetic candidate")
        metadata.create_all(engine)
        receipt = persist_new_scenario_b(
            engine, events=fixture.sample.events, review=fixture.review, report=report,
        )
        iid = receipt["incident_id"]
        if tuple(receipt[k] for k in ("event_count", "detection_count", "reason_count", "node_count", "edge_count")) != (8, 5, 4, 9, 11):
            raise RuntimeError("Unexpected demo fixture counts")
        verify_persisted_scenario_b_binding(
            engine, events=fixture.sample.events, review=fixture.review, report=report,
        )
        verify_loaded_scenario_b_storage(
            PostgresIncidentRepository(engine).get_by_id(iid),
            PostgresAttackPathRepository(engine).get_by_incident_id(iid),
            bundle=report["unpersisted_storage_handoff"], preview=report["canonical_preview"],
            **fixture.sample.inputs(detections=report["detections"], http_candidate=fixture.sample.http),
        )
        with engine.connect() as conn:
            counts = tuple(conn.execute(select(func.count()).select_from(t)).scalar_one()
                           for t in (events_table, detections_table, incidents_table))
        if counts != (8, 5, 1):
            raise RuntimeError("Unexpected demo database counts")
        print("Synthetic demo ready: 8 Events, 5 Detections, 1 Incident candidate, 4 Reasons, 9 Nodes, 11 Edges")
    finally:
        engine.dispose()


if __name__ == "__main__":
    seed()
