"""Compare the populated CI synthetic DB with its fresh logical restore.

Read-only verification. No dump, identifiers, raw rows or API bodies published.
"""
from __future__ import annotations

import os
from types import SimpleNamespace

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, select, text

from app.database import create_database_engine
from app.main import create_app
from app.repositories.postgres import metadata, PostgresEventRepository
from app.repositories.result_repository import PostgresDetectionRepository, PostgresIncidentRepository
from app.repositories.attack_path_repository import PostgresAttackPathRepository

SOURCE = "capstone_ci_ephemeral"
TARGET = "capstone_ci_restore"
MAX_ROWS = 2000


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def _guard():
    required = {"GITHUB_ACTIONS": "true", "RUN_EPHEMERAL_PG_API_TESTS": "1",
                "DB_HOST": "127.0.0.1", "DB_PORT": "5432",
                "DB_USER": "capstone_ci", "DB_NAME": SOURCE}
    require(all(os.getenv(k) == v for k, v in required.items()),
            "Only the dedicated CI service is permitted")


def _snapshot(engine, name):
    with engine.connect() as conn:
        conn.execute(text("SET TRANSACTION READ ONLY"))
        require(tuple(conn.execute(text("SELECT current_database(), current_user")).one())
                == (name, "capstone_ci"), "Unexpected database identity")
        inspector = inspect(conn)
        expected = {table.name for table in metadata.sorted_tables}
        require(set(inspector.get_table_names(schema="public")) == expected,
                "Unexpected public table set")
        schema, rows = {}, {}
        for table in metadata.sorted_tables:
            key = table.name
            columns = inspector.get_columns(key, schema="public")
            schema[key] = {
                "columns": [(c["name"], str(c["type"]), c["nullable"], c.get("default"))
                            for c in columns],
                "pk": inspector.get_pk_constraint(key, schema="public"),
                "fk": sorted(inspector.get_foreign_keys(key, schema="public"),
                             key=lambda x: x["name"] or ""),
                "unique": sorted(inspector.get_unique_constraints(key, schema="public"),
                                 key=lambda x: x["name"] or ""),
                "checks": sorted(inspector.get_check_constraints(key, schema="public"),
                                 key=lambda x: x["name"] or ""),
                "indexes": sorted(inspector.get_indexes(key, schema="public"),
                                  key=lambda x: x["name"] or ""),
            }
            require(len(table.primary_key.columns) > 0, "Expected table primary key")
            data = conn.execute(select(table).order_by(*table.primary_key.columns)
                                .limit(MAX_ROWS + 1)).mappings().all()
            require(0 < len(data) <= MAX_ROWS, "Empty or oversized synthetic table")
            rows[key] = [dict(row) for row in data]
        return schema, rows


# Only the four exact expressions observed in the PostgreSQL 16 CI dump
# round trip. Casting varchar[] to text[] vs each varchar element to text
# produces the same non-null text constants. No general SQL normalization.
_SEVERITIES = ("informational", "low", "medium", "high", "critical")
_CHECK_FORMS = {
    ("detections", "ck_detections_assessment"):
        ("assessment", ("suspicious_activity", "attack_attempt", "confirmed_activity"), False),
    ("detections", "ck_detections_severity"): ("severity", _SEVERITIES, False),
    ("incidents", "ck_incidents_severity"): ("severity", _SEVERITIES, True),
    ("incidents", "ck_incidents_status"):
        ("status", ("candidate", "under_review", "closed"), False),
}


def _array_check_forms(column, values, nullable):
    original = ", ".join(f"'{value}'::character varying" for value in values)
    restored = ", ".join(f"'{value}'::character varying::text" for value in values)
    a = f"{column}::text = ANY (ARRAY[{original}]::text[])"
    b = f"{column}::text = ANY (ARRAY[{restored}])"
    if nullable:
        a = f"{column} IS NULL OR ({a})"
        b = f"{column} IS NULL OR ({b})"
    return a, b


def _canonical_checks(table, checks):
    result = []
    for check in checks:
        item = dict(check)
        spec = _CHECK_FORMS.get((table, item["name"]))
        if spec is not None:
            original, restored = _array_check_forms(*spec)
            if item["sqltext"] == restored:
                item["sqltext"] = original
        result.append(item)
    return result


def _section_equal(table, section, left, right):
    if section == "checks":
        return _canonical_checks(table, left) == _canonical_checks(table, right)
    return left == right


def _require_equal_schema(source, restored):
    # Accept only the explicit equivalent array-cast forms above.
    # Compare every other reflected field without modification.
    if source == restored:
        return
    require(set(source) == set(restored), "Restored schema table set mismatch")
    differences = []
    for table in sorted(source):
        require(set(source[table]) == set(restored[table]), "Schema section mismatch")
        for section in sorted(source[table]):
            if not _section_equal(table, section, source[table][section], restored[table][section]):
                differences.append((table, section))
    # These are fixed application schema names, never row or evidence values.
    for table, section in differences:
        print(f"Schema mismatch: {table}.{section}", flush=True)
        # For this CI-only fabricated schema, DDL reflection details contain
        # no real records. Bound the diagnostic and restrict to fixed sections.
        for label, schema in (("source", source), ("restored", restored)):
            print(f"{label}: {repr(schema[table][section])[:2000]}", flush=True)
    if differences:
        raise RuntimeError("Restored schema mismatch")


def _api_snapshot(engine, rows):
    repos = SimpleNamespace(engine=engine, events=PostgresEventRepository(engine),
                            detections=PostgresDetectionRepository(engine),
                            incidents=PostgresIncidentRepository(engine),
                            attack_paths=PostgresAttackPathRepository(engine))
    paths = ["/events?limit=100", "/detections?limit=100", "/incidents?limit=100",
             "/statistics/detections",
             "/events/ci_browser_event_21",
             "/events/ci_browser_event_21/display",
             "/events/ci_browser_event_21/evidence/metadata",
             "/detections/ci_browser_detection_21",
             "/detections/ci_browser_detection_21/display"]
    for row in rows["scenario_b_reason_bindings"]:
        root = "/incidents/" + row["incident_id"]
        paths.extend([root, root + "/display", root + "/timeline", root + "/attack-path"])
    result = {}
    with TestClient(create_app(repositories=repos)) as client:
        for path in paths:
            response = client.get("/api/v1" + path)
            require(response.status_code == 200, "API readback failed")
            require(response.headers.get("Cache-Control") == "no-store",
                    "API cache boundary changed")
            result[path] = response.json()
    return result


def verify():
    _guard()
    source = create_database_engine()
    target = create_engine(source.url.set(database=TARGET), pool_pre_ping=True)
    try:
        schema, rows = _snapshot(source, SOURCE)
        restored_schema, restored_rows = _snapshot(target, TARGET)
        _require_equal_schema(schema, restored_schema)
        require(rows == restored_rows, "Restored table content or relationship mismatch")
        before = _api_snapshot(source, rows)
        after = _api_snapshot(target, restored_rows)
        require(before == after, "Restored API readback mismatch")
        require(_snapshot(source, SOURCE) == (schema, rows), "Source snapshot changed")
        require(_snapshot(target, TARGET) == (restored_schema, restored_rows), "Restored snapshot changed")
        print("PASS: synthetic logical backup/restore, "
              + str(len(rows)) + " tables, "
              + str(sum(len(v) for v in rows.values())) + " rows, "
              + str(len(before)) + " API responses")
    finally:
        target.dispose()
        source.dispose()


if __name__ == "__main__":
    verify()
