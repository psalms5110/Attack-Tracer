"""Isolated PostgreSQL -> real Repository -> FastAPI HTTP contract checks.

Only allowed on a disposable GitHub Actions service DB, never on a developer,
team, Lab, or production database. Uses fabricated, non-sensitive test Events.
No browser or application server port is opened by these tests.
"""
from __future__ import annotations

import os
from types import SimpleNamespace

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import inspect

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


@pytest.fixture(scope="module")
def api():
    _assert_disposable_ci_database()
    engine = create_database_engine()
    try:
        # Refuse to alter a reused DB. create_all is ONLY for this empty
        # ephemeral CI database, never a substitute for migrations.
        if inspect(engine).get_table_names(schema="public"):
            raise RuntimeError("CI PostgreSQL database must start empty")
        metadata.create_all(engine)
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
            yield client
    finally:
        # GitHub destroys the database service after the job. Do not drop
        # tables or delete any data; tests must not use a shared database.
        engine.dispose()


def _get_page(client, query=""):
    response = client.get("/api/v1/events" + ("?" + query if query else ""))
    assert response.status_code == 200, response.status_code
    return response.json()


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



def test_real_pg_evidence_endpoint_redacts_password(api):
    response = api.get("/api/v1/events/ci_pg_api_event_05/evidence")
    assert response.status_code == 200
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
