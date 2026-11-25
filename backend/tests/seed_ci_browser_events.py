"""Prepare fabricated browser E2E events in an EMPTY, disposable CI database.

Only the GitHub Actions ephemeral PostgreSQL service is permitted. This
standalone fixture does not alter Backend source code, migrations or Lab data.
"""
from __future__ import annotations

import os

from sqlalchemy import inspect

from app.database import create_database_engine
from app.repositories.postgres import PostgresEventRepository, metadata
from app.repositories.attack_path_repository import PostgresAttackPathRepository
from app.repositories.result_repository import (
    PostgresDetectionRepository,
    PostgresIncidentRepository,
)


def seed() -> None:
    required = {
        "GITHUB_ACTIONS": "true",
        "RUN_EPHEMERAL_PG_API_TESTS": "1",
        "DB_HOST": "127.0.0.1",
        "DB_PORT": "5432",
        "DB_NAME": "capstone_ci_ephemeral",
        "DB_USER": "capstone_ci",
    }
    if any(os.getenv(key) != value for key, value in required.items()):
        raise RuntimeError("Refusing to seed outside the isolated CI database")

    engine = create_database_engine()
    try:
        # No destructive cleanup. Only initialize a never-used disposable DB.
        if inspect(engine).get_table_names(schema="public"):
            raise RuntimeError("Refusing to seed a non-empty database schema")
        metadata.create_all(engine)
        repository = PostgresEventRepository(engine)
        for n in range(1, 26):
            source = "suricata" if n % 7 == 0 else ("auditd" if n % 11 == 0 else "nginx")
            action = {
                "nginx": "http_request",
                "suricata": "flow",
                "auditd": "process_execution",
            }[source]
            category = {"nginx": "web", "suricata": "network", "auditd": "host"}[source]
            repository.save({
                "schema_version": "0.1.0",
                "event_id": f"ci_browser_event_{n:02d}",
                "timestamp": f"2026-10-14T12:{n:02d}:00Z",
                "source_type": source,
                "event_category": category,
                "event_action": action,
                "host": None,
                "user": None,
                "process": None,
                "src_ip": "192.0.2.10" if n % 2 else "203.0.113.20",
                "src_port": None,
                "dst_ip": "198.51.100.20",
                "dst_port": 80,
                "http": {"method": "GET", "url_path": "/ci-event", "status_code": 200}
                if source == "nginx" else None,
                "source_fields": {"fixture": "browser-ci"},
                "raw_ref": {"source_id": "isolated-ci", "record_locator": f"fabricated:{n}"},
                "raw_event": {"fixture": "browser-ci"},
            })
        # Synthetic results only; no Lab/WEB-001 data in CI.
        detection_repository = PostgresDetectionRepository(engine)
        for n in (21, 25):
            detection_repository.save({
                "schema_version": "0.1.0",
                "detection_id": f"ci_browser_detection_{n}",
                "rule_id": "CI-SYNTHETIC",
                "rule_version": "0.1.0",
                "detected_at": f"2026-10-14T12:{n:02d}:02Z",
                "detection_type": "synthetic_observation",
                "severity": "low",
                "confidence": None,
                "reason": "Fabricated browser fixture, not an attack",
                "event_ids": [f"ci_browser_event_{n}"],
                "matched_fields": {},
                "assessment": "suspicious_activity",
            })

        incident_repository = PostgresIncidentRepository(engine)
        incident_repository.save({
            "schema_version": "0.1.0",
            "incident_id": "ci_browser_incident_01",
            "title": "Synthetic browser E2E candidate, not a real incident",
            "status": "candidate",
            "start_time": "2026-10-14T12:21:00Z",
            "end_time": "2026-10-14T12:25:00Z",
            "severity": None,
            "confidence": None,
            "event_ids": ["ci_browser_event_21", "ci_browser_event_25"],
            "detection_ids": ["ci_browser_detection_21", "ci_browser_detection_25"],
            "correlation_reasons": [{
                "reason_id": "ci_browser_reason_01",
                "description": "[inferred] Fabricated same-request relationship",
                "event_ids": ["ci_browser_event_21", "ci_browser_event_25"],
            }],
        })

        # CI-only fabricated stored Attack Path for read-only browser testing.
        # The labels/relations intentionally contain marker text to detect UI
        # leakage: the frontend must NOT display backend free-text values.
        PostgresAttackPathRepository(engine).save(
            "ci_browser_incident_01",
            nodes=[
                {"node_id": "ci_browser_node_client", "entity_type": "ip",
                 "label": "PRIVATE-LABEL-SOURCE"},
                {"node_id": "ci_browser_node_server", "entity_type": "service",
                 "label": "PRIVATE-LABEL-TARGET"},
                {"node_id": "ci_browser_node_process", "entity_type": "process",
                 "label": "PRIVATE-LABEL-PROCESS"},
            ],
            edges=[
                {"edge_id": "ci_browser_edge_observed",
                 "from_node": "ci_browser_node_client",
                 "to_node": "ci_browser_node_server",
                 "relation": "PRIVATE-RELATION-NOT-FOR-UI",
                 "evidence_kind": "observed",
                 "event_ids": ["ci_browser_event_21"], "reason_id": None},
                {"edge_id": "ci_browser_edge_inferred",
                 "from_node": "ci_browser_node_server",
                 "to_node": "ci_browser_node_process",
                 "relation": "PRIVATE-INFERRED-NOT-FOR-UI",
                 "evidence_kind": "inferred",
                 "event_ids": ["ci_browser_event_25"],
                 "reason_id": "ci_browser_reason_01"},
            ],
        )

        print("Prepared 25 fabricated browser events + 2 detections + 1 candidate incident + 1 path in disposable CI PostgreSQL")
    finally:
        engine.dispose()


if __name__ == "__main__":
    seed()
