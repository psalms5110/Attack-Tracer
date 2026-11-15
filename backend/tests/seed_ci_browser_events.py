"""Prepare fabricated browser E2E events in an EMPTY, disposable CI database.

Only the GitHub Actions ephemeral PostgreSQL service is permitted. This
standalone fixture does not alter Backend source code, migrations or Lab data.
"""
from __future__ import annotations

import os

from sqlalchemy import inspect

from app.database import create_database_engine
from app.repositories.postgres import PostgresEventRepository, metadata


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
        print("Prepared 25 fabricated browser events in disposable CI PostgreSQL")
    finally:
        engine.dispose()


if __name__ == "__main__":
    seed()
