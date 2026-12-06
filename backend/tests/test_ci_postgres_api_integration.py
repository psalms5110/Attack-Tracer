"""Isolated PostgreSQL -> real Repository -> FastAPI HTTP contract checks.

Only allowed on a disposable GitHub Actions service DB, never on a developer,
team, Lab, or production database. Uses fabricated, non-sensitive test Events.
No browser or application server port is opened by these tests.
"""
from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import inspect, select

from app.database import create_database_engine
from app.main import create_app
from app.repositories.postgres import PostgresEventRepository, metadata
from app.repositories.result_repository import (
    PostgresDetectionRepository,
    PostgresIncidentRepository,
)
from app.repositories.attack_path_repository import (
    PostgresAttackPathRepository,
)

# The test value is fabricated at runtime; never store credential-like fixture
# strings in Git history, even when there is no real secret behind them.
SENSITIVE_FIELD = ''.join(('pass', 'word'))


def _assert_disposable_ci_database():
    required = {
        "GITHUB_ACTIONS": "true",
        "RUN_EPHEMERAL_PG_API_TESTS": "1",
        "DB_NAME": "capstone_ci_ephemeral",
        "DB_USER": "capstone_ci",
        "DB_HOST": "127.0.0.1",
        "DB_PORT": "5432",
    }
    if any(os.getenv(key) != value for key, value in required.items()):
        pytest.skip("Ephemeral GitHub Actions PostgreSQL service only")


def _event(number, *, timestamp, source, ip):
    return {
        "schema_version": "0.1.0",
        "event_id": f"ci_pg_api_event_{number:02d}",
        "timestamp": timestamp,
        "source_type": source,
        "event_category": "host" if source == "auditd" else (
            "network" if source == "suricata" else "web"
        ),
        "event_action": "process_execution" if source == "auditd" else (
            "flow" if source == "suricata" else "http_request"
        ),
        "host": None,
        "user": None,
        "process": None,
        "src_ip": ip,
        "src_port": None,
        "dst_ip": "198.51.100.50",
        "dst_port": 80,
        "http": {
            "method": "GET",
            "url_path": "/?token=synthetic-test-only",
            "status_code": 200,
        } if source == "nginx" else None,
        "source_fields": {"cookie": "synthetic-cookie-not-for-api"},
        "raw_ref": {
            "source_id": "ci-ephemeral-only",
            "record_locator": f"fabricated:{number}",
        },
        "raw_event": {
            SENSITIVE_FIELD: f"fixture-value-{number}",
            "method": "GET",
        },
    }


# The exact pre-#103 schema, excluding only the new additive table.
LEGACY_TABLES = tuple(table for table in metadata.sorted_tables
                      if table.name != "scenario_b_reason_bindings")
LEGACY_NAMES = {
    "events", "detections", "detection_events", "incidents", "incident_events",
    "incident_detections", "correlation_reasons", "correlation_reason_events",
    "incident_attack_paths",
}


def _legacy_snapshot(engine):
    """Compare every column and relationship, not just table counts."""
    with engine.connect() as connection:
        return {
            table.name: [dict(row) for row in connection.execute(
                select(table).order_by(*table.primary_key.columns)
            ).mappings()]
            for table in LEGACY_TABLES
        }


def _apply_binding_migration(engine):
    """Execute the actual SQL file, including its BEGIN and COMMIT.

    Only the disposable CI engine is accepted. Autocommit here means the SQL
    script itself owns the transaction; never embed BEGIN/COMMIT in engine.begin().
    """
    _assert_disposable_ci_database()
    if (engine.url.host, engine.url.port, engine.url.database, engine.url.username) != (
        "127.0.0.1", 5432, "capstone_ci_ephemeral", "capstone_ci"
    ):
        raise RuntimeError("unexpected migration target")
    script = (Path(__file__).resolve().parents[1] / "migrations" /
              "001_scenario_b_reason_bindings.sql").read_text(encoding="utf-8")
    with engine.connect() as connection:
        connection = connection.execution_options(isolation_level="AUTOCOMMIT")
        with connection.connection.driver_connection.cursor() as cursor:
            try:
                cursor.execute(script, prepare=False)
                # Consume any remaining results of the multi-statement script.
                while cursor.nextset():
                    pass
            except Exception:
                cursor.execute("ROLLBACK")
                raise


def _legacy_api_snapshot(client):
    routes = (
        "/api/v1/events?limit=20",
        "/api/v1/events/ci_pg_api_event_05",
        "/api/v1/events/ci_pg_api_event_05/evidence/metadata",
        "/api/v1/detections?limit=20",
        "/api/v1/detections/ci_pg_api_detection_01",
        "/api/v1/incidents?limit=20",
        "/api/v1/incidents/ci_pg_api_incident_01",
        "/api/v1/incidents/ci_pg_api_incident_01/timeline",
        "/api/v1/incidents/ci_pg_api_incident_01/attack-path",
    )
    result = {}
    for route in routes:
        response = client.get(route)
        assert response.status_code == 200
        result[route] = response.json()
    return result


@pytest.fixture(scope="module")
def api():
    _assert_disposable_ci_database()
    engine = create_database_engine()
    try:
        # Refuse to alter a reused DB. create_all is ONLY for this empty
        # ephemeral CI database, never a substitute for migrations.
        if inspect(engine).get_table_names(schema="public"):
            raise RuntimeError("CI PostgreSQL database must start empty")
        assert {table.name for table in LEGACY_TABLES} == LEGACY_NAMES
        metadata.create_all(engine, tables=LEGACY_TABLES)
        assert set(inspect(engine).get_table_names(schema="public")) == LEGACY_NAMES
        event_repository = PostgresEventRepository(engine)
        detection_repository = PostgresDetectionRepository(engine)
        incident_repository = PostgresIncidentRepository(engine)
        attack_path_repository = PostgresAttackPathRepository(engine)

        for event in [
            _event(1, timestamp="2026-10-14T12:48:00Z",
                   source="nginx", ip="192.0.2.10"),
            _event(2, timestamp="2026-10-14T12:48:00Z",
                   source="nginx", ip="192.0.2.10"),
            _event(3, timestamp="2026-10-14T12:49:00Z",
                   source="suricata", ip="192.0.2.10"),
            _event(4, timestamp="2026-10-14T12:50:00Z",
                   source="auditd", ip="203.0.113.20"),
            _event(5, timestamp="2026-10-14T12:51:00Z",
                   source="nginx", ip="192.0.2.10"),
        ]:
            event_repository.save(event)

        detection_repository.save({
            "schema_version": "0.1.0",
            "detection_id": "ci_pg_api_detection_01",
            "rule_id": "ci_test_rule",
            "rule_version": "1.0.0",
            "detected_at": "2026-10-14T12:49:30Z",
            "detection_type": "test_detection",
            "severity": "medium",
            "confidence": 0.85,
            "reason": "Synthetic integration test detection",
            "event_ids": [
                "ci_pg_api_event_01",
                "ci_pg_api_event_03",
            ],
            "matched_fields": {"src_ip": "192.0.2.10"},
            "assessment": "suspicious_activity",
        })

        incident_repository.save({
            "schema_version": "0.1.0",
            "incident_id": "ci_pg_api_incident_01",
            "title": "Synthetic integration test incident",
            "status": "candidate",
            "start_time": "2026-10-14T12:48:00Z",
            "end_time": "2026-10-14T12:49:00Z",
            "severity": "medium",
            "confidence": 0.85,
            "event_ids": [
                "ci_pg_api_event_01",
                "ci_pg_api_event_02",
                "ci_pg_api_event_03",
            ],
            "detection_ids": ["ci_pg_api_detection_01"],
            "correlation_reasons": [
                {
                    "reason_id": "ci_pg_api_reason_01",
                    "description": "Synthetic shared source IP correlation",
                    "event_ids": [
                        "ci_pg_api_event_01",
                        "ci_pg_api_event_03",
                    ],
                }
            ],
        })

        attack_path_repository.save(
            "ci_pg_api_incident_01",
            nodes=[
                {
                    "node_id": "ci_node_01",
                    "entity_type": "ip",
                    "label": "192.0.2.10",
                },
                {
                    "node_id": "ci_node_02",
                    "entity_type": "host",
                    "label": "synthetic-web-server",
                },
            ],
            edges=[
                {
                    "edge_id": "ci_edge_01",
                    "from_node": "ci_node_01",
                    "to_node": "ci_node_02",
                    "relation": "connected_to",
                    "evidence_kind": "observed",
                    "event_ids": ["ci_pg_api_event_01"],
                    "reason_id": None,
                },
                {
                    "edge_id": "ci_edge_02",
                    "from_node": "ci_node_01",
                    "to_node": "ci_node_02",
                    "relation": "correlated_with",
                    "evidence_kind": "inferred",
                    "event_ids": ["ci_pg_api_event_03"],
                    "reason_id": "ci_pg_api_reason_01",
                },
            ],
        )

        repositories = SimpleNamespace(
            events=event_repository,
            detections=detection_repository,
            incidents=incident_repository,
            attack_paths=attack_path_repository,
            engine=engine,
        )
        with TestClient(create_app(repositories=repositories)) as client:
            before = _legacy_snapshot(engine)
            assert all(before.values()), "every legacy table must contain seed data"
            api_before = _legacy_api_snapshot(client)
            _apply_binding_migration(engine)
            assert set(inspect(engine).get_table_names(schema="public")) == (
                LEGACY_NAMES | {"scenario_b_reason_bindings"})
            assert _legacy_snapshot(engine) == before
            assert _legacy_api_snapshot(client) == api_before
            # All downstream Repository/API/atomicity/reuse tests now use
            # the migrated legacy database, not metadata.create_all's new table.
            yield client
    finally:
        # GitHub destroys the database service after the job. Do not drop
        # tables or delete any data; tests must not use a shared database.
        engine.dispose()


def _get_page(client, query=""):
    response = client.get("/api/v1/events" + ("?" + query if query else ""))
    assert response.status_code == 200, response.status_code
    return response.json()


def test_existing_schema_migration_constraints_and_repeat_failure(api):
    """The migrated table matches the intended contract; reapply fails closed."""
    from psycopg.errors import DuplicateTable
    from sqlalchemy import insert
    from sqlalchemy.exc import IntegrityError
    from app.repositories.postgres import scenario_b_reason_bindings_table

    engine = api.app.state.repositories.engine
    table = scenario_b_reason_bindings_table
    inspector = inspect(engine)
    columns = {col["name"]: col for col in inspector.get_columns(table.name)}
    assert set(columns) == {"incident_id", "policy", "binding_sha256", "binding"}
    assert all(not col["nullable"] for col in columns.values())
    assert columns["binding_sha256"]["type"].length == 64
    assert columns["binding"]["type"].__class__.__name__ == "JSONB"
    assert inspector.get_pk_constraint(table.name)["constrained_columns"] == ["incident_id"]
    foreign_keys = inspector.get_foreign_keys(table.name)
    assert len(foreign_keys) == 1
    assert foreign_keys[0]["constrained_columns"] == ["incident_id"]
    assert foreign_keys[0]["referred_table"] == "incident_attack_paths"
    assert foreign_keys[0]["referred_columns"] == ["incident_id"]
    assert {c["name"] for c in inspector.get_check_constraints(table.name)} == {
        "ck_scenario_b_binding_policy", "ck_scenario_b_binding_digest",
        "ck_scenario_b_binding_object", "ck_scenario_b_binding_identity",
    }
    before = _legacy_snapshot(engine)
    api_before = _legacy_api_snapshot(api)
    with engine.connect() as connection:
        assert connection.execute(select(table)).first() is None  # no invented backfill

    # Same SQL script, no IF NOT EXISTS. A repeated application is a failure,
    # not a successful no-op hiding a partial or different schema.
    with pytest.raises(DuplicateTable):
        _apply_binding_migration(engine)
    assert _legacy_snapshot(engine) == before
    assert _legacy_api_snapshot(api) == api_before

    iid = "ci_pg_api_incident_01"
    policy = "scenario_b_incident_scoped_reason_v0.1.0"
    digest = "a" * 64
    binding = {"incident_id": iid, "policy": policy, "binding_sha256": digest}
    valid_columns = dict(incident_id=iid, policy=policy, binding_sha256=digest, binding=binding)
    cases = [
        (dict(valid_columns, incident_id="missing-ci-incident",
              binding=dict(binding, incident_id="missing-ci-incident")), "23503"),
        (dict(valid_columns, policy="wrong-policy",
              binding=dict(binding, policy="wrong-policy")), "23514"),
        (dict(valid_columns, binding_sha256="bad",
              binding=dict(binding, binding_sha256="bad")), "23514"),
        (dict(valid_columns, binding=[]), "23514"),
        (dict(valid_columns, binding=dict(binding, incident_id="wrong-ci-incident")), "23514"),
    ]
    for values, sqlstate in cases:
        with pytest.raises(IntegrityError) as error:
            with engine.begin() as connection:
                connection.execute(insert(table).values(**values))
        assert error.value.orig.sqlstate == sqlstate
    with engine.connect() as connection:
        assert connection.execute(select(table)).first() is None
    assert _legacy_snapshot(engine) == before
    assert _legacy_api_snapshot(api) == api_before


def _commit_between_queries(engine, table, operation, write, *, count=True):
    """Deterministic interleaving on two connections without sleeps."""
    from sqlalchemy import event
    fired = []

    def after_execute(conn, cursor, statement, parameters, context, executemany):
        sql = " ".join(statement.lower().split())
        if fired or not sql.startswith("select ") or f"from {table} " not in sql + " ":
            return
        if count != sql.startswith("select count("):
            return
        fired.append(True)
        write()

    event.listen(engine, "after_cursor_execute", after_execute)
    try:
        result = operation()
        assert fired == [True], "expected query interleaving did not occur"
        return result
    finally:
        event.remove(engine, "after_cursor_execute", after_execute)


@pytest.mark.parametrize("kind", ["events", "detections", "incidents"])
def test_multi_statement_page_snapshot_during_committed_insert(api, kind):
    from sqlalchemy import delete
    from app.repositories.postgres import (
        events_table, detections_table, detection_events_table, incidents_table,
        incident_events_table, incident_detections_table, correlation_reasons_table,
        correlation_reason_events_table,
    )
    repos = api.app.state.repositories
    engine = repos.engine
    _assert_disposable_ci_database()
    route = f"/api/v1/{kind}?limit=100&offset=0"
    def page():
        response = api.get(route)
        assert response.status_code == 200
        return response.json()
    before = page()
    assert before["total"] == len(before["items"])
    identity = f"ci_snapshot_{kind}_new"
    if kind == "events":
        record = _event(98, timestamp="2026-10-14T12:52:00Z",
                        source="nginx", ip="192.0.2.98")
        record["event_id"] = identity
        key = "event_id"
        cleanup = [(events_table, events_table.c.event_id == identity)]
    elif kind == "detections":
        record = repos.detections.get_by_id("ci_pg_api_detection_01")
        record["detection_id"] = identity
        key = "detection_id"
        cleanup = [(detection_events_table, detection_events_table.c.detection_id == identity),
                   (detections_table, detections_table.c.detection_id == identity)]
    else:
        record = repos.incidents.get_by_id("ci_pg_api_incident_01")
        record["incident_id"] = identity
        reason = "ci_snapshot_reason_new"
        record["correlation_reasons"][0]["reason_id"] = reason
        key = "incident_id"
        cleanup = [(correlation_reason_events_table, correlation_reason_events_table.c.reason_id == reason),
                   (correlation_reasons_table, correlation_reasons_table.c.reason_id == reason),
                   (incident_events_table, incident_events_table.c.incident_id == identity),
                   (incident_detections_table, incident_detections_table.c.incident_id == identity),
                   (incidents_table, incidents_table.c.incident_id == identity)]
    assert identity not in {item[key] for item in before["items"]}
    try:
        during = _commit_between_queries(
            engine, kind, page, lambda: getattr(repos, kind).save(record))
        assert during == before
        after = page()
        assert after["total"] == before["total"] + 1
        assert len(after["items"]) == len(before["items"]) + 1
        assert identity in {item[key] for item in after["items"]}
    finally:
        with engine.begin() as connection:
            for table, predicate in cleanup:
                connection.execute(delete(table).where(predicate))
    assert page() == before


@pytest.mark.parametrize("kind", ["detections", "incidents"])
def test_detail_snapshot_during_committed_membership_change(api, kind):
    from sqlalchemy import insert, delete
    from app.repositories.postgres import detection_events_table, incident_events_table
    repos = api.app.state.repositories
    engine = repos.engine
    _assert_disposable_ci_database()
    if kind == "detections":
        table = detection_events_table
        key, identity = "detection_id", "ci_pg_api_detection_01"
    else:
        table = incident_events_table
        key, identity = "incident_id", "ci_pg_api_incident_01"
    added = "ci_pg_api_event_05"
    route = f"/api/v1/{kind}/{identity}"
    def detail():
        response = api.get(route)
        assert response.status_code == 200
        return response.json()
    before = detail()
    assert added not in before["event_ids"]
    def write():
        with engine.begin() as connection:
            connection.execute(insert(table).values(**{key: identity, "event_id": added}))
    try:
        during = _commit_between_queries(engine, kind, detail, write, count=False)
        assert during == before
        after = detail()
        assert set(after["event_ids"]) == set(before["event_ids"]) | {added}
    finally:
        with engine.begin() as connection:
            connection.execute(delete(table).where(
                table.c[key] == identity, table.c.event_id == added))
    assert detail() == before


def test_read_snapshot_transaction_options_do_not_leak(api):
    from sqlalchemy import text
    from app.repositories.read_snapshot import read_snapshot
    engine = api.app.state.repositories.engine
    # Single-slot pool forces the same physical connection to be reused.
    from sqlalchemy import create_engine
    isolated = create_engine(engine.url, pool_size=1, max_overflow=0)
    try:
        with isolated.connect() as connection:
            default_level = connection.get_isolation_level()
            default_readonly = connection.execute(text("SHOW transaction_read_only")).scalar_one()
            pid = connection.execute(text("SELECT pg_backend_pid()")).scalar_one()
        with read_snapshot(isolated) as connection:
            assert connection.execute(text("SELECT pg_backend_pid()")).scalar_one() == pid
            assert connection.execute(text("SHOW transaction_isolation")).scalar_one() == "repeatable read"
            assert connection.execute(text("SHOW transaction_read_only")).scalar_one() == "on"
        with isolated.connect() as connection:
            assert connection.get_isolation_level() == default_level
            assert connection.execute(text("SELECT pg_backend_pid()")).scalar_one() == pid
            assert connection.execute(text("SHOW transaction_read_only")).scalar_one() == default_readonly
    finally:
        isolated.dispose()


def test_real_pg_api_paging_and_stable_equal_timestamp_order(api):
    first = _get_page(api, "limit=2&offset=0")
    assert (first["total"], first["limit"], first["offset"]) == (5, 2, 0)
    assert [e["event_id"] for e in first["items"]] == [
        "ci_pg_api_event_05", "ci_pg_api_event_04",
    ]
    middle = _get_page(api, "limit=2&offset=2")
    assert [e["event_id"] for e in middle["items"]] == [
        "ci_pg_api_event_03", "ci_pg_api_event_01",
    ]
    last = _get_page(api, "limit=2&offset=4")
    assert [e["event_id"] for e in last["items"]] == ["ci_pg_api_event_02"]
    assert last["total"] == 5
    assert _get_page(api, "limit=2&offset=6") == {
        "items": [], "total": 5, "limit": 2, "offset": 6,
    }


def test_real_pg_api_source_ip_and_utc_time_filters(api):
    page = _get_page(
        api,
        "source_type=nginx&src_ip=192.0.2.10"
        "&from=2026-10-14T12%3A48%3A00Z"
        "&to=2026-10-14T12%3A50%3A00Z"
        "&limit=20&offset=0",
    )
    assert page["total"] == 2
    assert [e["event_id"] for e in page["items"]] == [
        "ci_pg_api_event_01", "ci_pg_api_event_02",
    ]
    assert all(e["source_type"] == "nginx" for e in page["items"])


def test_real_pg_api_empty_filter_does_not_fall_back_to_mock(api):
    empty = _get_page(api, "src_ip=192.0.2.99&limit=20&offset=0")
    assert empty == {"items": [], "total": 0, "limit": 20, "offset": 0}


def test_real_pg_api_validation_and_missing_event(api):
    for query in (
        "limit=101", "limit=0", "offset=-1",
        "src_ip=invalid-ip", "source_type=unsupported",
        "from=2026-10-14T12%3A50%3A00Z&to=2026-10-14T12%3A48%3A00Z",
        "from=2026-10-14T12%3A48%3A00",  # timezone is mandatory
    ):
        response = api.get("/api/v1/events?" + query)
        assert response.status_code == 422, query
        assert response.json()["error"]["code"] in ("VALIDATION_ERROR", "HTTP_ERROR")
    assert api.get("/api/v1/events/nonexistent-ci-event").status_code == 404


def test_real_pg_api_event_view_does_not_expose_stored_evidence(api):
    response = api.get("/api/v1/events/ci_pg_api_event_05")
    assert response.status_code == 200
    body = response.json()
    assert set(body).isdisjoint({"raw_event", "raw_ref", "source_fields"})
    assert body["event_id"] == "ci_pg_api_event_05"
    assert body["http"]["method"] == "GET"
    assert "fixture-value-5" not in response.text

    listing = api.get("/api/v1/events?limit=20")
    assert listing.status_code == 200
    assert "fixture-value-5" not in listing.text
    assert "synthetic-cookie-not-for-api" not in listing.text
    assert "fabricated:5" not in listing.text



def test_real_pg_evidence_endpoint_redacts_password(api, monkeypatch):
    # Anonymous full Evidence reads are denied by default, even with DB data.
    monkeypatch.delenv("EVIDENCE_READ_TOKEN", raising=False)
    denied = api.get("/api/v1/events/ci_pg_api_event_05/evidence")
    assert denied.status_code == 503
    assert "fixture-value-5" not in denied.text

    metadata = api.get("/api/v1/events/ci_pg_api_event_05/evidence/metadata")
    assert metadata.status_code == 200
    assert metadata.json() == {
        "event_id": "ci_pg_api_event_05",
        "source_type": "nginx",
        "has_raw_reference": True,
        "has_redacted_record": True,
        "redacted": True,
    }
    assert "fixture-value-5" not in metadata.text
    assert "raw_ref" not in metadata.json()
    assert "redacted_raw_event" not in metadata.json()
    assert metadata.headers["cache-control"] == "no-store"

    # A disposable CI-only secret unlocks the already-redacted full response.
    token = "ci-test-only-" + "x" * 48
    monkeypatch.setenv("EVIDENCE_READ_TOKEN", token)
    for headers in ({}, {"Authorization": "Bearer " + "n" * 48}):
        unauthorized = api.get("/api/v1/events/ci_pg_api_event_05/evidence", headers=headers)
        assert unauthorized.status_code == 401
        assert unauthorized.headers["www-authenticate"] == "Bearer"
        assert "record_locator" not in unauthorized.text
    response = api.get(
        "/api/v1/events/ci_pg_api_event_05/evidence",
        headers={"Authorization": "Bearer " + token},
    )
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    body = response.json()
    assert body["redacted"] is True
    assert body["redacted_raw_event"][SENSITIVE_FIELD] == "[REDACTED]"
    assert "fixture-value-5" not in response.text


def test_real_pg_detection_list_and_detail(api):
    listing = api.get("/api/v1/detections?limit=20&offset=0")
    assert listing.status_code == 200
    body = listing.json()

    assert body["total"] == 1
    assert len(body["items"]) == 1
    assert body["items"][0]["detection_id"] == "ci_pg_api_detection_01"
    assert body["items"][0]["event_ids"] == [
        "ci_pg_api_event_01",
        "ci_pg_api_event_03",
    ]

    detail = api.get("/api/v1/detections/ci_pg_api_detection_01")
    assert detail.status_code == 200
    assert detail.json()["assessment"] == "suspicious_activity"
    assert detail.json()["confidence"] == 0.85


def test_real_pg_detection_statistics(api):
    from sqlalchemy import func
    from app.repositories.postgres import detections_table

    # Check against an independent grouped query, never the list-page size.
    engine = api.app.state.repositories.engine
    with engine.connect() as connection:
        rows = connection.execute(
            select(detections_table.c.rule_id, detections_table.c.severity, func.count())
            .group_by(detections_table.c.rule_id, detections_table.c.severity)
        ).all()
    rules = dict.fromkeys(("DET-001", "DET-002", "DET-003", "DET-004", "other"), 0)
    severities = dict.fromkeys(("informational", "low", "medium", "high", "critical", "unknown"), 0)
    for rule, severity, count in rows:
        rules[rule if rule in rules else "other"] += count
        severities[severity if severity in severities else "unknown"] += count
    response = api.get("/api/v1/statistics/detections")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    body = response.json()
    assert body["total"] == sum(rules.values())
    assert body["total"] > 0
    assert {x["rule_id"]: x["count"] for x in body["by_rule"]} == rules
    assert {x["severity"]: x["count"] for x in body["by_severity"]} == severities
    assert set(body) == {"total", "by_rule", "by_severity"}
    assert "ci_test_rule" not in response.text


def test_real_pg_incident_list_and_detail(api):
    listing = api.get("/api/v1/incidents?limit=20&offset=0")
    assert listing.status_code == 200
    body = listing.json()

    assert body["total"] == 1
    assert len(body["items"]) == 1
    assert body["items"][0]["incident_id"] == "ci_pg_api_incident_01"

    detail = api.get("/api/v1/incidents/ci_pg_api_incident_01")
    assert detail.status_code == 200
    incident = detail.json()

    assert incident["event_ids"] == [
        "ci_pg_api_event_01",
        "ci_pg_api_event_02",
        "ci_pg_api_event_03",
    ]
    assert incident["detection_ids"] == ["ci_pg_api_detection_01"]
    assert incident["correlation_reasons"][0]["reason_id"] == (
        "ci_pg_api_reason_01"
    )


def test_real_pg_result_filters(api):
    # This runs before generated Scenario B inserts; existing fixture has one
    # medium/other Detection and one medium/candidate Incident.
    cases = [
        ("detections", "rule_id=other&severity=medium", 1),
        ("detections", "rule_id=other&severity=high", 0),
        ("detections", "rule_id=DET-001", 0),
        ("incidents", "severity=medium&status=candidate", 1),
        ("incidents", "severity=unknown", 0),
        ("incidents", "status=closed", 0),
    ]
    for collection, query, count in cases:
        url = f"/api/v1/{collection}?{query}&limit=1"
        response = api.get(url)
        assert response.status_code == 200
        body = response.json()
        assert body["total"] == count
        assert len(body["items"]) == count
        if count and collection == "detections":
            assert body["items"][0]["event_ids"] == [
                "ci_pg_api_event_01", "ci_pg_api_event_03",
            ]
        if count and collection == "incidents":
            assert body["items"][0]["detection_ids"] == ["ci_pg_api_detection_01"]
            assert len(body["items"][0]["correlation_reasons"]) == 1
        next_page = api.get(url + "&offset=1").json()
        assert next_page == {"total": count, "items": [], "limit": 1, "offset": 1}


def test_real_pg_incident_timeline_uses_stored_event_relationships(api):
    response = api.get(
        "/api/v1/incidents/ci_pg_api_incident_01/timeline"
    )
    assert response.status_code == 200
    body = response.json()

    assert body["incident_id"] == "ci_pg_api_incident_01"
    assert [item["event_id"] for item in body["items"]] == [
        "ci_pg_api_event_01",
        "ci_pg_api_event_02",
        "ci_pg_api_event_03",
    ]
    assert [item["observed_at"] for item in body["items"]] == [
        "2026-10-14T12:48:00Z",
        "2026-10-14T12:48:00Z",
        "2026-10-14T12:49:00Z",
    ]
    assert [item["label"] for item in body["items"]] == [
        "http_request",
        "http_request",
        "flow",
    ]


def test_real_pg_incident_attack_path_returns_stored_nodes_and_edges(api):
    response = api.get(
        "/api/v1/incidents/ci_pg_api_incident_01/attack-path"
    )
    assert response.status_code == 200
    body = response.json()

    assert body["incident_id"] == "ci_pg_api_incident_01"
    assert [node["node_id"] for node in body["nodes"]] == [
        "ci_node_01",
        "ci_node_02",
    ]
    assert [edge["evidence_kind"] for edge in body["edges"]] == [
        "observed",
        "inferred",
    ]
    assert body["edges"][0]["event_ids"] == ["ci_pg_api_event_01"]
    assert body["edges"][0]["reason_id"] is None
    assert body["edges"][1]["event_ids"] == ["ci_pg_api_event_03"]
    assert body["edges"][1]["reason_id"] == "ci_pg_api_reason_01"


def test_real_pg_result_api_missing_resources_return_404(api):
    paths = [
        "/api/v1/detections/nonexistent-ci-detection",
        "/api/v1/incidents/nonexistent-ci-incident",
        "/api/v1/incidents/nonexistent-ci-incident/timeline",
        "/api/v1/incidents/nonexistent-ci-incident/attack-path",
    ]

    for path in paths:
        response = api.get(path)
        assert response.status_code == 404, path
        assert response.json()["error"]["code"] == "NOT_FOUND"


@pytest.mark.parametrize(
    ("evidence_kind", "event_ids", "reason_id", "message"),
    [
        ("inferred", ["ci_pg_api_event_02"], "ci_pg_api_reason_01",
         "belong to its referenced reason"),
        ("inferred", ["ci_pg_api_event_01", "ci_pg_api_event_02"],
         "ci_pg_api_reason_01", "belong to its referenced reason"),
        ("observed", ["ci_pg_api_event_02"], "ci_pg_api_reason_01",
         "belong to its referenced reason"),
        ("observed", ["ci_pg_api_event_01"], "ci_pg_api_reason_missing",
         "reason must belong to this Incident"),
        ("inferred", ["ci_pg_api_event_01"], "ci_pg_api_reason_missing",
         "reason must belong to this Incident"),
    ],
)
def test_real_pg_attack_path_rejects_unrelated_reason_evidence(
    api, evidence_kind, event_ids, reason_id, message,
):
    # Event 02 belongs to the Incident but not to Reason 01. The already
    # stored valid graph must survive every rejected save unchanged.
    repository = api.app.state.repositories.attack_paths
    incident_id = "ci_pg_api_incident_01"
    before = repository.get_by_incident_id(incident_id)
    assert before is not None
    edge = dict(before["edges"][1], evidence_kind=evidence_kind,
                event_ids=event_ids, reason_id=reason_id)
    with pytest.raises(ValueError, match=message):
        repository.save(incident_id, before["nodes"], [edge])
    assert repository.get_by_incident_id(incident_id) == before


def test_zz_detector_generated_recon_web_attack_path_pg_api_round_trip(api):
    """Real DET-001/002 + Correlation producer, disposable DB, live FastAPI.

    The fixture is synthetic, not a replay of protected Lab evidence.
    Only CI's isolated PostgreSQL is writable; the module-scoped `api`
    fixture enforces that and initializes the empty disposable database.
    """
    from sqlalchemy import delete, select

    from detection_engine.attack_path import build_attack_path

    from detection_engine.provenance_roundtrip import (
        verify_loaded_incident_provenance,
    )
    from test_incident_integration import IncidentPathIntegrationTests
    from app.repositories.postgres import (
        correlation_reason_events_table,
        correlation_reasons_table,
        detection_events_table,
        detections_table,
        incident_detections_table,
        incident_events_table,
        incidents_table,
        incident_attack_paths_table,
        events_table,
    )

    synthetic = IncidentPathIntegrationTests(
        "test_combined_candidate_contains_six_events_three_detections_two_reasons"
    )
    synthetic.setUp()
    generated = synthetic.build()
    candidate = generated["incident"]
    sidecar = generated["unpersisted_provenance_record"]
    events = synthetic.events
    detections = synthetic.detections

    assert len(events) == 6
    assert len(detections) == 3
    assert len(candidate["event_ids"]) == 6
    assert len(candidate["detection_ids"]) == 3
    assert len(candidate["correlation_reasons"]) == 2
    assert candidate["status"] == "candidate"
    assert candidate["severity"] is None
    assert candidate["confidence"] is None

    repos = api.app.state.repositories
    event_ids = [record["event_id"] for record in events]
    detection_ids = [record["detection_id"] for record in detections]
    reason_ids = [
        reason["reason_id"] for reason in candidate["correlation_reasons"]
    ]
    incident_id = candidate["incident_id"]

    # Before any writes, prove that all fixture identifiers are unused.
    # The disposable DB is private to this serial test suite.
    with repos.engine.connect() as connection:
        for column, ids in (
            (events_table.c.event_id, event_ids),
            (detections_table.c.detection_id, detection_ids),
            (incidents_table.c.incident_id, [incident_id]),
            (correlation_reasons_table.c.reason_id, reason_ids),
            (incident_attack_paths_table.c.incident_id, [incident_id]),
        ):
            assert connection.execute(
                select(column).where(column.in_(ids))
            ).first() is None

    path = build_attack_path(
        candidate, events=events, detections=detections,
        provenance_records=[sidecar], verified_run=synthetic.manifest,
    )
    assert path is not None
    assert path["incident_id"] == incident_id
    assert len(path["nodes"]) == 5
    assert len(path["edges"]) == 6
    inferred = [edge for edge in path["edges"] if edge["evidence_kind"] == "inferred"]
    assert len(inferred) == 1
    assert inferred[0]["reason_id"] == sidecar["reason_id"]
    assert set(inferred[0]["event_ids"]) == set(sidecar["event_ids"])

    # Saving producer output is the subject of the test: we do not fabricate
    # Backend-shaped Detection/Incident IDs or skip the actual rule engines.
    # No production, Lab, or developer database is ever referenced.
    try:
        for event in events:
            repos.events.save(event)
        for detection in detections:
            repos.detections.save(detection)
        repos.incidents.save(candidate)

        for detection in detections:
            stored_detection = repos.detections.get_by_id(detection["detection_id"])
            assert stored_detection is not None
            assert set(stored_detection["event_ids"]) == set(detection["event_ids"])
            assert stored_detection["rule_id"] == detection["rule_id"]
            assert stored_detection["assessment"] == "suspicious_activity"

        loaded = repos.incidents.get_by_id(incident_id)
        assert loaded is not None
        assert loaded["status"] == "candidate"
        assert loaded["severity"] is None
        assert loaded["confidence"] is None
        assert set(loaded["event_ids"]) == set(candidate["event_ids"])
        assert set(loaded["detection_ids"]) == set(candidate["detection_ids"])
        loaded_reasons = {
            reason["reason_id"]: reason for reason in loaded["correlation_reasons"]
        }
        assert set(loaded_reasons) == set(reason_ids)
        for reason in candidate["correlation_reasons"]:
            stored_reason = loaded_reasons[reason["reason_id"]]
            assert set(stored_reason["event_ids"]) == set(reason["event_ids"])
            assert stored_reason["description"] == reason["description"]

        # DB relationship queries reorder IDs. The original unpersisted
        # Provenance sidecar must still agree with the retrieved Incident.
        assert verify_loaded_incident_provenance(loaded, sidecar) is True

        detail_response = api.get(f"/api/v1/incidents/{incident_id}")
        assert detail_response.status_code == 200
        detail = detail_response.json()
        assert detail["incident_id"] == incident_id
        assert detail["status"] == "candidate"
        assert detail["severity"] is None
        assert detail["confidence"] is None
        assert set(detail["event_ids"]) == set(candidate["event_ids"])
        assert set(detail["detection_ids"]) == set(candidate["detection_ids"])
        assert {
            reason["reason_id"] for reason in detail["correlation_reasons"]
        } == set(reason_ids)
        assert "unpersisted_provenance_record" not in detail
        assert "raw_event" not in detail
        assert "raw_ref" not in detail
        assert synthetic.manifest["verification_ref"] not in detail_response.text

        timeline_response = api.get(f"/api/v1/incidents/{incident_id}/timeline")
        assert timeline_response.status_code == 200
        timeline = timeline_response.json()
        assert timeline["incident_id"] == incident_id
        assert len(timeline["items"]) == 6
        assert {item["event_id"] for item in timeline["items"]} == set(event_ids)
        from datetime import datetime
        timeline_keys = [
            (datetime.fromisoformat(item["observed_at"].replace("Z", "+00:00")),
             item["event_id"])
            for item in timeline["items"]
        ]
        assert timeline_keys == sorted(timeline_keys)
        # No path is automatically created by Incident persistence.
        endpoint = f"/api/v1/incidents/{incident_id}/attack-path"
        assert api.get(endpoint).status_code == 404

        # Use the genuine builder output, not manually authored graph rows.
        repos.attack_paths.save(incident_id, path["nodes"], path["edges"])
        assert repos.attack_paths.get_by_incident_id(incident_id) == path
        response = api.get(endpoint)
        assert response.status_code == 200
        assert response.json() == path
        for forbidden in (
            "192.0.2.10", "192.0.2.20", "id=1%27",
            synthetic.manifest["verification_ref"], "raw_ref",
            "raw_event", "record_locator", "synthetic_run_1",
        ):
            assert forbidden not in response.text

        # Each graph reference must still resolve through the API Incident
        # and its persisted Reasons. A graph must not promote a candidate.
        reason_events = {
            reason["reason_id"]: set(reason["event_ids"])
            for reason in detail["correlation_reasons"]
        }
        for edge in response.json()["edges"]:
            assert set(edge["event_ids"]) <= set(detail["event_ids"])
            if edge["reason_id"] is not None:
                assert set(edge["event_ids"]) <= reason_events[edge["reason_id"]]
        assert api.get(f"/api/v1/incidents/{incident_id}").json()["status"] == "candidate"
    finally:
        # Remove ONLY the fabricated rows created by this test, even if an
        # assertion failed. Existing module fixture rows remain unchanged.
        # This code is unreachable outside the guarded disposable CI DB.
        with repos.engine.begin() as connection:
            connection.execute(
                delete(incident_attack_paths_table).where(
                    incident_attack_paths_table.c.incident_id == incident_id
                )
            )
            connection.execute(
                delete(correlation_reason_events_table).where(
                    correlation_reason_events_table.c.reason_id.in_(reason_ids)
                )
            )
            connection.execute(
                delete(correlation_reasons_table).where(
                    correlation_reasons_table.c.reason_id.in_(reason_ids)
                )
            )
            connection.execute(
                delete(incident_detections_table).where(
                    incident_detections_table.c.incident_id == incident_id
                )
            )
            connection.execute(
                delete(incident_events_table).where(
                    incident_events_table.c.incident_id == incident_id
                )
            )
            connection.execute(
                delete(incidents_table).where(
                    incidents_table.c.incident_id == incident_id
                )
            )
            connection.execute(
                delete(detection_events_table).where(
                    detection_events_table.c.detection_id.in_(detection_ids)
                )
            )
            connection.execute(
                delete(detections_table).where(
                    detections_table.c.detection_id.in_(detection_ids)
                )
            )
            connection.execute(
                delete(events_table).where(events_table.c.event_id.in_(event_ids))
            )


def test_zz_full_scenario_b_partial_and_full_postgres_api_round_trip(api):
    """Generated partial and full candidates share Events but not storage Reasons.

    The module fixture enforces an initially empty, isolated CI service DB.
    Review flags and all input Events are fabricated; no actual Lab evidence.
    """
    from copy import deepcopy
    from sqlalchemy import delete, select, func
    from sqlalchemy.exc import IntegrityError
    from detection_engine.attack_path import build_attack_path
    from detection_engine.incident_integration import reconstruct_recon_web_incident
    from detection_engine.recon_web import correlate_recon_web
    from detection_engine.scenario_b import reconstruct_scenario_b
    from detection_engine.scenario_b_storage import (
        prepare_scenario_b_storage, verify_loaded_scenario_b_storage,
    )
    from detection_engine.provenance_roundtrip import verify_loaded_incident_provenance
    from test_scenario_b import ScenarioBTests
    from app.repositories.postgres import (
        correlation_reason_events_table, correlation_reasons_table,
        detection_events_table, detections_table, incident_detections_table,
        incident_events_table, incidents_table, incident_attack_paths_table,
        events_table,
    )

    _assert_disposable_ci_database()
    sample = ScenarioBTests()
    sample.setUp()
    inputs = sample.inputs(http_candidate=sample.http)
    common = dict(events=sample.events, detections=sample.detections,
                  verified_run=sample.manifest)
    rw, = correlate_recon_web(**common)
    partial = reconstruct_recon_web_incident(rw, **common, http_candidate=sample.http)
    partial_inc = partial["incident"]
    partial_path = build_attack_path(
        partial_inc, **common,
        provenance_records=[partial["unpersisted_provenance_record"]],
    )
    preview = reconstruct_scenario_b(**inputs)
    assert preview is not None
    bundle = prepare_scenario_b_storage(preview, **inputs)
    full = bundle["incident"]
    path = bundle["attack_path"]
    partial_id, full_id = partial_inc["incident_id"], full["incident_id"]
    assert partial_id != full_id
    old_ids = {r["reason_id"] for r in partial_inc["correlation_reasons"]}
    canonical_ids = {r["reason_id"] for r in preview["incident"]["correlation_reasons"]}
    scoped_ids = {r["reason_id"] for r in full["correlation_reasons"]}
    assert len(old_ids & canonical_ids) == 2
    assert old_ids.isdisjoint(scoped_ids)
    assert len(scoped_ids) == 4
    assert (len(full["event_ids"]), len(full["detection_ids"])) == (8, 5)
    assert (len(path["nodes"]), len(path["edges"])) == (9, 11)

    repos = api.app.state.repositories
    event_ids = [e["event_id"] for e in sample.events]
    det_ids = [d["detection_id"] for d in sample.detections]
    incident_ids = [partial_id, full_id]
    cleanup_reasons = sorted(canonical_ids | scoped_ids | old_ids)
    tables = (events_table, detections_table, detection_events_table,
              incidents_table, incident_events_table, incident_detections_table,
              correlation_reasons_table, correlation_reason_events_table,
              incident_attack_paths_table)

    def counts():
        with repos.engine.connect() as connection:
            return tuple(connection.execute(select(func.count()).select_from(t)).scalar_one()
                         for t in tables)

    # Guard every ID that the test could insert or clean up, including
    # canonical IDs used by the deliberate failing insertion.
    with repos.engine.connect() as connection:
        for column, ids in (
            (events_table.c.event_id, event_ids),
            (detections_table.c.detection_id, det_ids),
            (incidents_table.c.incident_id, incident_ids),
            (correlation_reasons_table.c.reason_id, cleanup_reasons),
            (incident_attack_paths_table.c.incident_id, incident_ids),
        ):
            assert connection.execute(select(column).where(column.in_(ids))).first() is None
    baseline = counts()
    full_url = f"/api/v1/incidents/{full_id}"
    partial_url = f"/api/v1/incidents/{partial_id}"

    def get_json(url):
        response = api.get(url)
        assert response.status_code == 200, response.status_code
        return response.json()

    try:
        for event in sample.events:
            repos.events.save(event)
        for detection in sample.detections:
            repos.detections.save(detection)
        repos.incidents.save(partial_inc)
        repos.attack_paths.save(partial_id, partial_path["nodes"], partial_path["edges"])
        partial_before = get_json(partial_url)
        partial_graph_before = get_json(partial_url + "/attack-path")
        assert verify_loaded_incident_provenance(
            partial_before, partial["unpersisted_provenance_record"]
        )
        assert partial_graph_before == partial_path

        # Show the real global PK failure without the storage projection,
        # and check transaction rollback including membership and Reasons.
        before_conflict = counts()
        with pytest.raises(IntegrityError):
            repos.incidents.save(preview["incident"])
        assert counts() == before_conflict
        assert repos.incidents.get_by_id(full_id) is None
        assert api.get(full_url).status_code == 404
        assert get_json(partial_url) == partial_before

        # Same full candidate with the proposed scoped Reason IDs succeeds.
        repos.incidents.save(full)
        assert api.get(full_url + "/attack-path").status_code == 404
        before_path = counts()
        # Even a valid Event shared by both Incidents cannot justify a
        # cross-Incident Reason or a same-Incident unrelated Reason.
        inferred = [e for e in path["edges"] if e["evidence_kind"] == "inferred"]
        recon_edge = next(e for e in inferred
                          if e["relation"] == "candidate_recon_precedes_web")
        old_recon = partial["unpersisted_provenance_record"]["reason_id"]
        wrong_owner = dict(recon_edge, reason_id=old_recon)
        with pytest.raises(ValueError, match="reason must belong to this Incident"):
            repos.attack_paths.save(full_id, path["nodes"], [wrong_owner])
        wrong_event = dict(recon_edge, event_ids=[sample.f["event_id"]])
        with pytest.raises(ValueError, match="belong to its referenced reason"):
            repos.attack_paths.save(full_id, path["nodes"], [wrong_event])
        assert counts() == before_path
        assert repos.attack_paths.get_by_incident_id(full_id) is None

        repos.attack_paths.save(full_id, path["nodes"], path["edges"])
        loaded = repos.incidents.get_by_id(full_id)
        loaded_path = repos.attack_paths.get_by_incident_id(full_id)
        assert verify_loaded_scenario_b_storage(
            loaded, loaded_path, bundle=bundle, preview=preview, **inputs
        )
        detail = get_json(full_url)
        api_path = get_json(full_url + "/attack-path")
        assert verify_loaded_scenario_b_storage(
            detail, api_path, bundle=bundle, preview=preview, **inputs
        )
        timeline = get_json(full_url + "/timeline")
        assert timeline["incident_id"] == full_id
        assert [item["event_id"] for item in timeline["items"]] == full["event_ids"]
        assert len(timeline["items"]) == 8
        assert {item["label"] for item in timeline["items"]} >= {
            "flow", "http_request", "process_exec",
        }
        for detection in sample.detections:
            result = get_json("/api/v1/detections/" + detection["detection_id"])
            assert result["rule_id"] == detection["rule_id"]
            assert set(result["event_ids"]) == set(detection["event_ids"])
            assert result["assessment"] == "suspicious_activity"
        reason_events = {r["reason_id"]: set(r["event_ids"]) for r in detail["correlation_reasons"]}
        for edge in api_path["edges"]:
            assert set(edge["event_ids"]) <= set(detail["event_ids"])
            if edge["reason_id"] is not None:
                assert set(edge["event_ids"]) == reason_events[edge["reason_id"]]
        assert len(inferred) == 3
        for forbidden in ("PRIVATE-", "synthetic-private", "raw_ref", "raw_event",
                          "record_locator", "unpersisted_reason_binding", "binding_sha256",
                          "192.0.2.", "198.51.100.20"):
            assert forbidden not in str(detail)
            assert forbidden not in str(api_path)

        # Duplicate insert is a rejection, not silent overwrite or success.
        before_retry = counts()
        with pytest.raises(IntegrityError):
            repos.incidents.save(deepcopy(full))
        with pytest.raises(IntegrityError):
            repos.attack_paths.save(full_id, path["nodes"], path["edges"])
        assert counts() == before_retry
        assert get_json(full_url) == detail
        assert get_json(full_url + "/attack-path") == api_path
        assert get_json(partial_url) == partial_before
        assert get_json(partial_url + "/attack-path") == partial_graph_before
    finally:
        # Only IDs proven unused before this test; disposable CI DB only.
        with repos.engine.begin() as connection:
            for table, column, ids in (
                (incident_attack_paths_table, incident_attack_paths_table.c.incident_id, incident_ids),
                (correlation_reason_events_table, correlation_reason_events_table.c.reason_id, cleanup_reasons),
                (correlation_reasons_table, correlation_reasons_table.c.reason_id, cleanup_reasons),
                (incident_detections_table, incident_detections_table.c.incident_id, incident_ids),
                (incident_events_table, incident_events_table.c.incident_id, incident_ids),
                (incidents_table, incidents_table.c.incident_id, incident_ids),
                (detection_events_table, detection_events_table.c.detection_id, det_ids),
                (detections_table, detections_table.c.detection_id, det_ids),
                (events_table, events_table.c.event_id, event_ids),
            ):
                connection.execute(delete(table).where(column.in_(ids)))
    assert counts() == baseline

def test_zzz_offline_runner_atomic_new_run_persistence(api, monkeypatch):
    """Real PostgreSQL rollback after a late graph insert; no shared DB."""
    from copy import deepcopy
    from dataclasses import asdict
    from sqlalchemy import delete, func, insert, select, update
    from sqlalchemy.exc import IntegrityError
    from detection_engine.scenario_b_runner import analyze_reviewed_run
    from detection_engine.scenario_b_persistence import (
        persist_new_scenario_b, verify_persisted_scenario_b_binding,
    )
    from app.repositories.scenario_b_provenance_repository import PostgresScenarioBProvenanceRepository
    from detection_engine.scenario_b_storage import verify_loaded_scenario_b_storage
    from test_scenario_b import ScenarioBTests, BASE
    from app.repositories.postgres import (
        events_table, detections_table, detection_events_table, incidents_table,
        incident_events_table, incident_detections_table, correlation_reasons_table,
        correlation_reason_events_table, incident_attack_paths_table, scenario_b_reason_bindings_table,
    )

    _assert_disposable_ci_database()
    sample = ScenarioBTests()
    sample.setUp()
    review = dict(verified_run=sample.manifest, identity=asdict(sample.identity),
                  endpoint=asdict(sample.endpoint), web_host_links=[sample.wh],
                  host_outbound_links=[sample.ho], http_candidate=sample.http)
    report = analyze_reviewed_run(sample.events, review, detected_at=BASE)
    bundle = report["unpersisted_storage_handoff"]
    incident = bundle["incident"]
    iid = incident["incident_id"]
    eids = [event["event_id"] for event in sample.events]
    dids = [det["detection_id"] for det in report["detections"]]
    rids = [reason["reason_id"] for reason in incident["correlation_reasons"]]
    repos = api.app.state.repositories
    tables = (events_table, detections_table, detection_events_table, incidents_table,
              incident_events_table, incident_detections_table, correlation_reasons_table,
              correlation_reason_events_table, incident_attack_paths_table, scenario_b_reason_bindings_table)

    def counts():
        with repos.engine.connect() as connection:
            return tuple(connection.execute(select(func.count()).select_from(table)).scalar_one()
                         for table in tables)

    # Never clean up a record that existed before this test.
    with repos.engine.connect() as connection:
        for column, ids in (
            (events_table.c.event_id, eids), (detections_table.c.detection_id, dids),
            (incidents_table.c.incident_id, [iid]), (correlation_reasons_table.c.reason_id, rids),
            (incident_attack_paths_table.c.incident_id, [iid]),
            (scenario_b_reason_bindings_table.c.incident_id, [iid]),
        ):
            assert connection.execute(select(column).where(column.in_(ids))).first() is None
    baseline = counts()
    url = "/api/v1/incidents/" + iid
    args = dict(events=sample.events, review=review, report=report)
    try:
        altered = deepcopy(report)
        altered["unpersisted_storage_handoff"]["attack_path"]["edges"].pop()
        with pytest.raises(ValueError, match="differs"):
            persist_new_scenario_b(repos.engine, **dict(args, report=altered))
        incomplete = analyze_reviewed_run(sample.events, dict(review, web_host_links=[]), detected_at=BASE)
        with pytest.raises(ValueError, match="complete"):
            persist_new_scenario_b(repos.engine, **dict(args, report=incomplete))
        assert counts() == baseline

        # Run the real graph insert, then force a real PostgreSQL PK conflict
        # on the same connection. All preceding writes must disappear.
        original = PostgresAttackPathRepository._save_on_connection

        def fail_after_graph(self, connection, incident_id, nodes, edges):
            original(self, connection, incident_id, nodes, edges)
            connection.execute(insert(incident_attack_paths_table).values(
                incident_id=incident_id, nodes=nodes, edges=edges))

        with monkeypatch.context() as patch:
            patch.setattr(PostgresAttackPathRepository, "_save_on_connection", fail_after_graph)
            # Exercise the explicit override even if the caller supplied
            # an engine configured in AUTOCOMMIT mode.
            with pytest.raises(IntegrityError):
                persist_new_scenario_b(repos.engine.execution_options(
                    isolation_level="AUTOCOMMIT"), **args)
        assert counts() == baseline
        assert api.get(url).status_code == 404
        assert api.get(url + "/attack-path").status_code == 404
        assert all(repos.events.get_by_id(eid) is None for eid in eids)
        assert all(repos.detections.get_by_id(did) is None for did in dids)

        # Fail after the actual binding insert: all ten tables must roll back.
        original_binding = PostgresScenarioBProvenanceRepository._insert_on_connection

        def fail_after_binding(connection, binding):
            original_binding(connection, binding)
            original_binding(connection, binding)

        with monkeypatch.context() as patch:
            patch.setattr(PostgresScenarioBProvenanceRepository, "_insert_on_connection",
                          staticmethod(fail_after_binding))
            with pytest.raises(IntegrityError):
                persist_new_scenario_b(repos.engine, **args)
        assert counts() == baseline
        private_repo = PostgresScenarioBProvenanceRepository(repos.engine)
        assert private_repo.get_by_incident_id(iid) is None

        from detection_engine.scenario_b_workflow import build_run_package
        from detection_engine.scenario_b_persistence_workflow import (
            insert_workflow_storage, verify_workflow_storage,
        )
        package = build_run_package(sample.events, review, detected_at=BASE)
        workflow_args = dict(events=sample.events, review=review, package=package)
        receipt = insert_workflow_storage(repos.engine, **workflow_args)
        assert receipt == dict(status="committed", event_count=8, detection_count=5,
                               reason_count=4, node_count=9, edge_count=11,
                               replay_verified=True, external_review_authenticated=False,
                               database_written=True, provenance_persisted=True)
        assert verify_workflow_storage(repos.engine, **workflow_args)["incident_path_binding_verified"]
        after = counts()
        expected = (8, 5, sum(len(d["event_ids"]) for d in report["detections"]),
                    1, 8, 5, 4, sum(len(r["event_ids"]) for r in incident["correlation_reasons"]), 1, 1)
        assert tuple(a-b for a, b in zip(after, baseline)) == expected
        detail = api.get(url)
        graph = api.get(url + "/attack-path")
        assert detail.status_code == graph.status_code == 200
        assert verify_loaded_scenario_b_storage(
            detail.json(), graph.json(), bundle=bundle,
            preview=report["canonical_preview"],
            **sample.inputs(detections=report["detections"], http_candidate=sample.http))
        assert api.get(url + "/timeline").status_code == 200
        expected_binding = bundle["unpersisted_reason_binding"]
        assert private_repo.get_by_incident_id(iid) == expected_binding
        assert verify_persisted_scenario_b_binding(repos.engine, **args)
        for field in ("binding_sha256", "canonical_stage_records", "canonical_recon_provenance"):
            assert field not in detail.text and field not in graph.text
        # A digest recomputed over altered data is not independent replay.
        from detection_engine.web_host import event_fingerprint
        changed = deepcopy(expected_binding)
        changed["reason_bindings"][0]["canonical_reason_sha256"] = "0" * 64
        changed.pop("binding_sha256")
        changed["binding_sha256"] = event_fingerprint(changed)
        with repos.engine.begin() as connection:
            connection.execute(update(scenario_b_reason_bindings_table).where(
                scenario_b_reason_bindings_table.c.incident_id == iid).values(
                    binding=changed, binding_sha256=changed["binding_sha256"]))
        with pytest.raises(ValueError, match="differs"):
            verify_persisted_scenario_b_binding(repos.engine, **args)
        with pytest.raises(ValueError, match="differs"):
            verify_workflow_storage(repos.engine, **workflow_args)
        with repos.engine.begin() as connection:
            connection.execute(update(scenario_b_reason_bindings_table).where(
                scenario_b_reason_bindings_table.c.incident_id == iid).values(
                    binding=expected_binding, binding_sha256=expected_binding["binding_sha256"]))
        assert verify_persisted_scenario_b_binding(repos.engine, **args)
        # Duplicate run is rejected without modifying previously committed data.
        with pytest.raises(IntegrityError):
            persist_new_scenario_b(repos.engine, **args)
        assert counts() == after
        assert api.get(url).json() == detail.json()
        assert api.get(url + "/attack-path").json() == graph.json()
    finally:
        with repos.engine.begin() as connection:
            for table, column, ids in (
                (scenario_b_reason_bindings_table, scenario_b_reason_bindings_table.c.incident_id, [iid]),
                (incident_attack_paths_table, incident_attack_paths_table.c.incident_id, [iid]),
                (correlation_reason_events_table, correlation_reason_events_table.c.reason_id, rids),
                (correlation_reasons_table, correlation_reasons_table.c.reason_id, rids),
                (incident_detections_table, incident_detections_table.c.incident_id, [iid]),
                (incident_events_table, incident_events_table.c.incident_id, [iid]),
                (incidents_table, incidents_table.c.incident_id, [iid]),
                (detection_events_table, detection_events_table.c.detection_id, dids),
                (detections_table, detections_table.c.detection_id, dids),
                (events_table, events_table.c.event_id, eids),
            ):
                connection.execute(delete(table).where(column.in_(ids)))
    assert counts() == baseline

def test_zzzz_verified_reuse_preserves_partial_candidate(api, monkeypatch):
    """Six shared Events/three Detections, no overwrite, atomic new candidate."""
    from copy import deepcopy
    from dataclasses import asdict
    from datetime import timedelta
    from sqlalchemy import delete, func, insert, select, update
    from sqlalchemy.exc import IntegrityError
    from detection_engine.attack_path import build_attack_path
    from detection_engine.incident_integration import reconstruct_recon_web_incident
    from detection_engine.recon_web import correlate_recon_web
    from detection_engine.scenario_b_runner import analyze_reviewed_run
    from detection_engine.scenario_b_persistence import (
        persist_new_scenario_b, persist_scenario_b_with_verified_reuse,
        verify_persisted_scenario_b_binding,
    )
    from detection_engine.scenario_b_storage import verify_loaded_scenario_b_storage
    from app.repositories.scenario_b_provenance_repository import PostgresScenarioBProvenanceRepository
    from app.repositories.postgres import (
        events_table, detections_table, detection_events_table, incidents_table,
        incident_events_table, incident_detections_table, correlation_reasons_table,
        correlation_reason_events_table, incident_attack_paths_table, scenario_b_reason_bindings_table,
    )
    from test_scenario_b import ScenarioBTests, BASE

    _assert_disposable_ci_database()
    sample = ScenarioBTests()
    sample.setUp()
    review = dict(verified_run=sample.manifest, identity=asdict(sample.identity),
                  endpoint=asdict(sample.endpoint), web_host_links=[sample.wh],
                  host_outbound_links=[sample.ho], http_candidate=sample.http)
    report = analyze_reviewed_run(sample.events, review, detected_at=BASE)
    args = dict(events=sample.events, review=review, report=report)
    common = dict(events=sample.events, detections=report["detections"], verified_run=sample.manifest)
    rw, = correlate_recon_web(**common)
    partial = reconstruct_recon_web_incident(rw, **common, http_candidate=sample.http)
    old_inc = partial["incident"]
    old_path = build_attack_path(old_inc, **common,
                                 provenance_records=[partial["unpersisted_provenance_record"]])
    bundle = report["unpersisted_storage_handoff"]
    full = bundle["incident"]
    old_id, full_id = old_inc["incident_id"], full["incident_id"]
    ids = [old_id, full_id]
    eids = [e["event_id"] for e in sample.events]
    dids = [d["detection_id"] for d in report["detections"]]
    rids = [r["reason_id"] for inc in (old_inc, full) for r in inc["correlation_reasons"]]
    repos = api.app.state.repositories
    tables = (events_table, detections_table, detection_events_table, incidents_table,
              incident_events_table, incident_detections_table, correlation_reasons_table,
              correlation_reason_events_table, incident_attack_paths_table, scenario_b_reason_bindings_table)

    def counts():
        with repos.engine.connect() as conn:
            return tuple(conn.execute(select(func.count()).select_from(table)).scalar_one()
                         for table in tables)

    with repos.engine.connect() as conn:
        for col, values in (
            (events_table.c.event_id, eids), (detections_table.c.detection_id, dids),
            (incidents_table.c.incident_id, ids), (correlation_reasons_table.c.reason_id, rids),
            (incident_attack_paths_table.c.incident_id, ids),
            (scenario_b_reason_bindings_table.c.incident_id, ids),
        ):
            assert conn.execute(select(col).where(col.in_(values))).first() is None
    baseline = counts()
    old_url, full_url = "/api/v1/incidents/" + old_id, "/api/v1/incidents/" + full_id

    try:
        shared_events = [e for e in sample.events if e["event_id"] in old_inc["event_ids"]]
        shared_dets = [d for d in report["detections"] if d["detection_id"] in old_inc["detection_ids"]]
        assert (len(shared_events), len(shared_dets)) == (6, 3)
        for e in shared_events:
            repos.events.save(e)
        for d in shared_dets:
            repos.detections.save(d)
        repos.incidents.save(old_inc)
        repos.attack_paths.save(old_id, old_path["nodes"], old_path["edges"])
        partial_counts = counts()
        old_detail = api.get(old_url).json()
        old_graph = api.get(old_url + "/attack-path").json()
        old_events = {e["event_id"]: repos.events.get_by_id(e["event_id"]) for e in shared_events}
        old_dets = {d["detection_id"]: repos.detections.get_by_id(d["detection_id"]) for d in shared_dets}

        # The original insert-only method keeps its previous behavior.
        with pytest.raises(IntegrityError):
            persist_new_scenario_b(repos.engine, **args)
        assert counts() == partial_counts

        # Same ID, different raw reference. No API view/masking comparison.
        event = shared_events[-1]
        eid = event["event_id"]
        with repos.engine.begin() as conn:
            conn.execute(update(events_table).where(events_table.c.event_id == eid).values(
                raw_ref=dict(event["raw_ref"], record_locator="different-ci-record")))
        with pytest.raises(ValueError, match="existing Event differs"):
            persist_scenario_b_with_verified_reuse(repos.engine, **args)
        assert counts() == partial_counts
        with repos.engine.begin() as conn:
            conn.execute(update(events_table).where(events_table.c.event_id == eid).values(
                raw_ref=event["raw_ref"]))

        # Detection creation time is not silently reconciled to a new replay.
        det = shared_dets[-1]
        did = det["detection_id"]
        with repos.engine.begin() as conn:
            conn.execute(update(detections_table).where(detections_table.c.detection_id == did).values(
                detected_at=BASE + timedelta(seconds=1)))
        with pytest.raises(ValueError, match="existing Detection differs"):
            persist_scenario_b_with_verified_reuse(repos.engine, **args)
        assert counts() == partial_counts
        with repos.engine.begin() as conn:
            conn.execute(update(detections_table).where(detections_table.c.detection_id == did).values(
                detected_at=BASE))
        # Match the exact relationship set as well as the Detection row.
        member = det["event_ids"][0]
        with repos.engine.begin() as conn:
            conn.execute(delete(detection_events_table).where(
                detection_events_table.c.detection_id == did,
                detection_events_table.c.event_id == member))
        changed_counts = counts()
        with pytest.raises(ValueError, match="existing Detection membership differs"):
            persist_scenario_b_with_verified_reuse(repos.engine, **args)
        assert counts() == changed_counts
        with repos.engine.begin() as conn:
            conn.execute(insert(detection_events_table).values(detection_id=did, event_id=member))
        assert counts() == partial_counts

        # Late failure after the binding INSERT preserves old rows and
        # removes every new row; no partially upgraded Incident.
        original = PostgresScenarioBProvenanceRepository._insert_on_connection

        def fail_after_binding(connection, binding):
            original(connection, binding)
            original(connection, binding)

        with monkeypatch.context() as patch:
            patch.setattr(PostgresScenarioBProvenanceRepository, "_insert_on_connection",
                          staticmethod(fail_after_binding))
            with pytest.raises(IntegrityError):
                persist_scenario_b_with_verified_reuse(repos.engine, **args)
        assert counts() == partial_counts
        assert api.get(full_url).status_code == 404
        assert api.get(old_url).json() == old_detail
        assert api.get(old_url + "/attack-path").json() == old_graph

        receipt = persist_scenario_b_with_verified_reuse(repos.engine, **args)
        assert receipt["incident_id"] == full_id
        assert (receipt["reused_event_count"], receipt["inserted_event_count"],
                receipt["reused_detection_count"], receipt["inserted_detection_count"]) == (6, 2, 3, 2)
        new_dets = [d for d in report["detections"] if d["detection_id"] not in old_inc["detection_ids"]]
        expected = (2, 2, sum(len(d["event_ids"]) for d in new_dets),
                    1, 8, 5, 4, sum(len(r["event_ids"]) for r in full["correlation_reasons"]), 1, 1)
        after = counts()
        assert tuple(a-b for a,b in zip(after, partial_counts)) == expected
        assert verify_persisted_scenario_b_binding(repos.engine, **args)
        assert verify_loaded_scenario_b_storage(
            api.get(full_url).json(), api.get(full_url + "/attack-path").json(),
            bundle=bundle, preview=report["canonical_preview"],
            **sample.inputs(detections=report["detections"], http_candidate=sample.http))
        assert api.get(old_url).json() == old_detail
        assert api.get(old_url + "/attack-path").json() == old_graph
        assert all(repos.events.get_by_id(eid) == value for eid, value in old_events.items())
        assert all(repos.detections.get_by_id(did) == value for did, value in old_dets.items())
        # Even matching Events/Detections cannot turn a duplicate Incident into success.
        with pytest.raises(IntegrityError):
            persist_scenario_b_with_verified_reuse(repos.engine, **args)
        assert counts() == after
        assert api.get(old_url).json() == old_detail
    finally:
        with repos.engine.begin() as conn:
            for table, column, values in (
                (scenario_b_reason_bindings_table, scenario_b_reason_bindings_table.c.incident_id, ids),
                (incident_attack_paths_table, incident_attack_paths_table.c.incident_id, ids),
                (correlation_reason_events_table, correlation_reason_events_table.c.reason_id, rids),
                (correlation_reasons_table, correlation_reasons_table.c.reason_id, rids),
                (incident_detections_table, incident_detections_table.c.incident_id, ids),
                (incident_events_table, incident_events_table.c.incident_id, ids),
                (incidents_table, incidents_table.c.incident_id, ids),
                (detection_events_table, detection_events_table.c.detection_id, dids),
                (detections_table, detections_table.c.detection_id, dids),
                (events_table, events_table.c.event_id, eids),
            ):
                conn.execute(delete(table).where(column.in_(values)))
    assert counts() == baseline



def test_concurrent_same_run_insert_has_one_winner_and_no_partial_visibility(api, monkeypatch):
    """Two real PostgreSQL transactions contend on the same new Run IDs."""
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier, local
    from dataclasses import asdict
    from sqlalchemy import delete, text
    from sqlalchemy.exc import IntegrityError
    from detection_engine.scenario_b_runner import analyze_reviewed_run
    from detection_engine.scenario_b_persistence import (
        persist_new_scenario_b, verify_persisted_scenario_b_binding,
    )
    from app.repositories.scenario_b_provenance_repository import PostgresScenarioBProvenanceRepository
    from app.repositories.postgres import (
        events_table, detections_table, detection_events_table, incidents_table,
        incident_events_table, incident_detections_table, correlation_reasons_table,
        correlation_reason_events_table, incident_attack_paths_table, scenario_b_reason_bindings_table,
    )
    from test_scenario_b import ScenarioBTests, BASE

    _assert_disposable_ci_database()
    repos = api.app.state.repositories
    engine = repos.engine
    sample = ScenarioBTests()
    sample.setUp()
    review = dict(verified_run=sample.manifest, identity=asdict(sample.identity),
                  endpoint=asdict(sample.endpoint), web_host_links=[sample.wh],
                  host_outbound_links=[sample.ho], http_candidate=sample.http)
    report = analyze_reviewed_run(sample.events, review, detected_at=BASE)
    bundle = report["unpersisted_storage_handoff"]
    incident = bundle["incident"]
    iid = incident["incident_id"]
    eids = [row["event_id"] for row in sample.events]
    dids = [row["detection_id"] for row in report["detections"]]
    rids = [row["reason_id"] for row in incident["correlation_reasons"]]
    cleanup = (
        (scenario_b_reason_bindings_table, scenario_b_reason_bindings_table.c.incident_id, [iid]),
        (incident_attack_paths_table, incident_attack_paths_table.c.incident_id, [iid]),
        (correlation_reason_events_table, correlation_reason_events_table.c.reason_id, rids),
        (correlation_reasons_table, correlation_reasons_table.c.reason_id, rids),
        (incident_detections_table, incident_detections_table.c.incident_id, [iid]),
        (incident_events_table, incident_events_table.c.incident_id, [iid]),
        (incidents_table, incidents_table.c.incident_id, [iid]),
        (detection_events_table, detection_events_table.c.detection_id, dids),
        (detections_table, detections_table.c.detection_id, dids),
        (events_table, events_table.c.event_id, eids),
    )

    def snapshot():
        # Entire small disposable database, all columns, stable PK order.
        from app.repositories.read_snapshot import read_snapshot
        with read_snapshot(engine) as conn:
            return {table.name: [dict(row) for row in conn.execute(
                select(table).order_by(*table.primary_key.columns)
            ).mappings()] for table, _, _ in cleanup}

    with engine.connect() as conn:
        for table, column, ids in cleanup:
            assert conn.execute(select(column).where(column.in_(ids))).first() is None
    before = snapshot()
    barrier = Barrier(2)
    state = local()
    writer_pids = []
    before_commit = []
    original_event = PostgresEventRepository._save_on_connection
    original_binding = PostgresScenarioBProvenanceRepository._insert_on_connection

    def first_insert(self, connection, event):
        if not getattr(state, "started", False):
            state.started = True
            # Keep all waits bounded on the disposable service.
            connection.execute(text("SET LOCAL lock_timeout = '10s'"))
            connection.execute(text("SET LOCAL statement_timeout = '15s'"))
            writer_pids.append(connection.execute(text("SELECT pg_backend_pid()")).scalar_one())
            barrier.wait(timeout=15)
        return original_event(self, connection, event)

    def inspect_before_commit(connection, binding):
        original_binding(connection, binding)
        # Independent reader while all ten tables have uncommitted writes.
        before_commit.append(snapshot())

    def contender():
        try:
            receipt = persist_new_scenario_b(engine, events=sample.events, review=review, report=report)
            return "committed", receipt
        except IntegrityError as exc:
            return "conflict", exc.orig.sqlstate

    try:
        with monkeypatch.context() as patch:
            patch.setattr(PostgresEventRepository, "_save_on_connection", first_insert)
            patch.setattr(PostgresScenarioBProvenanceRepository, "_insert_on_connection",
                          staticmethod(inspect_before_commit))
            with ThreadPoolExecutor(max_workers=2) as pool:
                futures = [pool.submit(contender) for _ in range(2)]
                outcomes = [future.result(timeout=45) for future in futures]
        assert len(set(writer_pids)) == 2
        assert sorted(status for status, _ in outcomes) == ["committed", "conflict"]
        assert next(value for status, value in outcomes if status == "conflict") == "23505"
        receipt = next(value for status, value in outcomes if status == "committed")
        assert receipt["incident_id"] == iid and receipt["database_written"] is True
        assert before_commit == [before]
        after = snapshot()
        expected_counts = {
            "events": len(eids), "detections": len(dids),
            "detection_events": sum(len(d["event_ids"]) for d in report["detections"]),
            "incidents": 1, "incident_events": len(incident["event_ids"]),
            "incident_detections": len(incident["detection_ids"]),
            "correlation_reasons": len(rids),
            "correlation_reason_events": sum(len(r["event_ids"]) for r in incident["correlation_reasons"]),
            "incident_attack_paths": 1, "scenario_b_reason_bindings": 1,
        }
        for table, _, _ in cleanup:
            old, new = before[table.name], after[table.name]
            assert all(row in new for row in old)
            assert len(new) - len(old) == expected_counts[table.name]
        assert verify_persisted_scenario_b_binding(engine, events=sample.events, review=review, report=report)
        from detection_engine.scenario_b_storage import verify_loaded_scenario_b_storage
        url = "/api/v1/incidents/" + iid
        detail, graph = api.get(url), api.get(url + "/attack-path")
        assert detail.status_code == graph.status_code == 200
        assert verify_loaded_scenario_b_storage(
            detail.json(), graph.json(), bundle=bundle,
            preview=report["canonical_preview"],
            **sample.inputs(detections=report["detections"], http_candidate=sample.http))
    finally:
        with engine.begin() as conn:
            for table, column, ids in cleanup:
                conn.execute(delete(table).where(column.in_(ids)))
    assert snapshot() == before
