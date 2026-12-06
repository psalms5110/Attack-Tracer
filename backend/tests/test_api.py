
"""API contract tests using injected repositories (no PostgreSQL required)."""
from copy import deepcopy
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.main import create_app

from app.normalizers.sanitization import REDACTED

EVENT = {
    "schema_version": "0.1.0",
    "event_id": "evt-1",
    "timestamp": "2026-10-14T12:48:02Z",
    "source_type": "nginx",
    "event_category": "web",
    "event_action": "http_request",
    "host": None,
    "user": None,
    "process": None,
    "src_ip": "192.0.2.10",
    "src_port": None,
    "dst_ip": None,
    "dst_port": 80,
    "http": {
        "method": "GET",
        "url_path": "/",
        "status_code": 200,
    },
    "source_fields": {"private": "not exposed"},
    "raw_ref": {
        "source_id": "baseline-001-nginx",
        "record_locator": "lab/samples/nginx/baseline-001.log#L1",
    },
    "raw_event": {"password": "secret"},
}

DETECTION = {
    "schema_version": "0.1.0",
    "detection_id": "det-1",
    "rule_id": "rule-1",
    "rule_version": "1",
    "detected_at": "2026-10-14T12:49:02Z",
    "detection_type": "test",
    "severity": "low",
    "confidence": None,
    "reason": "test reason",
    "event_ids": ["evt-1"],
    "matched_fields": {},
    "assessment": "suspicious_activity",
}

INCIDENT = {
    "schema_version": "0.1.0",
    "incident_id": "inc-1",
    "title": "Test incident",
    "status": "candidate",
    "start_time": "2026-10-14T12:48:02Z",
    "end_time": "2026-10-14T12:49:02Z",
    "severity": None,
    "confidence": None,
    "event_ids": ["evt-1"],
    "detection_ids": ["det-1"],
    "correlation_reasons": [
        {
            "reason_id": "reason-1",
            "description": "Related events share a relevant connection",
            "event_ids": ["evt-1"],
        }
    ],
}

PATH = {
    "incident_id": "inc-1",
    "nodes": [
        {
            "node_id": "n1",
            "entity_type": "ip",
            "label": "192.0.2.10",
        },
        {
            "node_id": "n2",
            "entity_type": "ip",
            "label": "192.0.2.20",
        },
    ],
    "edges": [
        {
            "edge_id": "edge-1",
            "from_node": "n1",
            "to_node": "n2",
            "relation": "communicates_with",
            "evidence_kind": "observed",
            "event_ids": ["evt-1"],
            "reason_id": None,
        },
        {
            "edge_id": "edge-2",
            "from_node": "n1",
            "to_node": "n2",
            "relation": "inferred_connection",
            "evidence_kind": "inferred",
            "event_ids": ["evt-1"],
            "reason_id": "reason-1",
        },
    ],
}

EVIDENCE = {
    "event_id": "evt-1",
    "source_type": "nginx",
    "raw_ref": {
        "source_id": "baseline-001-nginx",
        "record_locator": (
            "lab/samples/nginx/baseline-001.log#L1"
        ),
    },
    "redacted_raw_event": {
        "password": "[REDACTED]",
    },
    "redacted": True,
}


class FakeEvents:
    def list_events(self, *, filters, limit, offset):
        return ([EVENT][offset:offset + limit], 1)

    def get_by_id(self, event_id):
        return EVENT if event_id == "evt-1" else None

    def get_timeline_events(self, event_ids):
        return {eid: row for eid in event_ids if (row := self.get_by_id(eid)) is not None}

    def get_evidence_by_event_id(self, event_id):
        return EVIDENCE if event_id == "evt-1" else None


class FakeDetections:
    def list_page(self, *, limit, offset):
        rows = [self.get_by_id("det-1")]
        rows = [row for row in rows if row is not None]
        return rows[offset:offset + limit], len(rows)

    def get_by_id(self, detection_id):
        return DETECTION if detection_id == "det-1" else None


class FakeIncidents:
    def list_page(self, *, limit, offset):
        rows = [self.get_by_id("inc-1")]
        rows = [row for row in rows if row is not None]
        return rows[offset:offset + limit], len(rows)

    def get_by_id(self, incident_id):
        return INCIDENT if incident_id == "inc-1" else None


class FakePaths:
    def get_by_incident_id(self, incident_id):
        return PATH if incident_id == "inc-1" else None


class FakeConnection:
    def __init__(self, ids):
        self.ids = ids

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, statement):
        # Listing endpoints are tested for route availability and pagination shape.
        class Result:
            def __init__(self, ids):
                self.ids = ids

            def scalar_one(self):
                return len(self.ids)

            def scalars(self):
                return self

            def all(self):
                return self.ids

        return Result(self.ids)


class FakeEngine:
    def connect(self):
        return FakeConnection(["det-1"])


def client():
    repos = SimpleNamespace(
        events=FakeEvents(),
        detections=FakeDetections(),
        incidents=FakeIncidents(),
        attack_paths=FakePaths(),
        engine=FakeEngine(),
    )
    return TestClient(create_app(repositories=repos))


def test_event_view_excludes_internal_fields():
    response = client().get("/api/v1/events/evt-1")

    assert response.status_code == 200

    body = response.json()
    assert body["event_id"] == "evt-1"
    assert "raw_event" not in body
    assert "raw_ref" not in body
    assert "source_fields" not in body


def test_event_list_pagination_and_filter_validation():
    c = client()

    response = c.get(
        "/api/v1/events?limit=10&offset=0&src_ip=192.0.2.10"
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert c.get("/api/v1/events?limit=101").status_code == 422
    assert c.get(
        "/api/v1/events?src_ip=not-an-ip"
    ).status_code == 422


def test_detection_and_incident_detail():
    c = client()

    detection = c.get("/api/v1/detections/det-1")
    assert detection.status_code == 200
    assert detection.json()["event_ids"] == ["evt-1"]

    incident = c.get("/api/v1/incidents/inc-1")
    assert incident.status_code == 200

    incident_body = incident.json()
    assert incident_body["event_ids"] == ["evt-1"]
    assert incident_body["detection_ids"] == ["det-1"]

    # Incident의 Correlation Reason이 관련 Event를 참조하는지 확인
    reasons = incident_body["correlation_reasons"]
    assert len(reasons) == 1
    assert reasons[0]["reason_id"] == "reason-1"
    assert reasons[0]["event_ids"] == ["evt-1"]


def test_timeline_attack_path_and_evidence(monkeypatch):
    token = "synthetic-test-token-only-" + "x" * 40
    monkeypatch.setenv("EVIDENCE_READ_TOKEN", token)
    headers = {"Authorization": "Bearer " + token}
    c = client()

    # Timeline 조회
    timeline = c.get("/api/v1/incidents/inc-1/timeline")
    assert timeline.status_code == 200
    assert timeline.json()["items"][0]["label"] == "http_request"

    # Attack Path 조회
    attack_path = c.get("/api/v1/incidents/inc-1/attack-path")
    assert attack_path.status_code == 200

    path_body = attack_path.json()

    assert path_body["incident_id"] == "inc-1"
    assert len(path_body["edges"]) == 2

    observed_edge = next(
        edge for edge in path_body["edges"]
        if edge["evidence_kind"] == "observed"
    )

    inferred_edge = next(
        edge for edge in path_body["edges"]
        if edge["evidence_kind"] == "inferred"
    )

    # 관측된 Edge는 Event를 참조하고 Reason은 필수가 아님
    assert observed_edge["event_ids"] == ["evt-1"]
    assert observed_edge["reason_id"] is None

    # 추론된 Edge는 Event와 Reason을 모두 참조
    assert inferred_edge["event_ids"] == ["evt-1"]
    assert inferred_edge["reason_id"] == "reason-1"

    # Incident의 Reason과 inferred Edge의 Reason이 연결되는지 확인
    incident = c.get("/api/v1/incidents/inc-1")
    assert incident.status_code == 200

    reasons = incident.json()["correlation_reasons"]

    matching_reason = next(
        reason for reason in reasons
        if reason["reason_id"] == inferred_edge["reason_id"]
    )

    assert "evt-1" in matching_reason["event_ids"]

    # Incident가 참조하는 Event와 Edge가 참조하는 Event의 일치 확인
    incident_event_ids = incident.json()["event_ids"]

    assert "evt-1" in incident_event_ids
    assert set(observed_edge["event_ids"]).issubset(
        set(incident_event_ids)
    )
    assert set(inferred_edge["event_ids"]).issubset(
        set(incident_event_ids)
    )

    # Attack Path Edge가 참조하는 Event의 Evidence 연결 확인
    for edge in path_body["edges"]:
        for event_id in edge["event_ids"]:
            edge_evidence = c.get(
                f"/api/v1/events/{event_id}/evidence", headers=headers
            )

            assert edge_evidence.status_code == 200
            assert edge_evidence.json()["event_id"] == event_id
            assert edge_evidence.json()["raw_ref"]["record_locator"]

    # Evidence API의 반환 데이터 및 마스킹 확인
    evidence = c.get("/api/v1/events/evt-1/evidence", headers=headers)
    assert evidence.status_code == 200

    body = evidence.json()

    assert body["event_id"] == "evt-1"
    assert body["source_type"] == "nginx"
    assert body["raw_ref"]["source_id"] == "baseline-001-nginx"
    assert (
        body["raw_ref"]["record_locator"]
        == "lab/samples/nginx/baseline-001.log#L1"
    )
    assert body["redacted"] is True
    assert body["redacted_raw_event"]["password"] == "[REDACTED]"


def test_not_found_error_contract():
    response = client().get("/api/v1/events/missing")

    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "NOT_FOUND",
            "message": "Resource not found",
        }
    }


def test_openapi_document_is_available():
    response = client().get("/openapi.json")

    assert response.status_code == 200
    assert "/api/v1/events" in response.json()["paths"]


def test_evidence_not_found_returns_404(monkeypatch):
    token = "synthetic-test-token-only-" + "x" * 40
    monkeypatch.setenv("EVIDENCE_READ_TOKEN", token)
    response = client().get(
        "/api/v1/events/missing/evidence",
        headers={"Authorization": "Bearer " + token},
    )

    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "NOT_FOUND",
            "message": "Resource not found",
        }
    }

def test_detection_apis_redact_sensitive_values(monkeypatch):
    detection = deepcopy(DETECTION)
    detection["reason"] = "Authentication failed: password=secret123"
    detection["matched_fields"] = {
        "api_key": "api-secret",
        "message": "session=abc123",
        "username": "tester",
    }
    detection["assessment"] = "suspicious_activity"

    monkeypatch.setattr(
        FakeDetections,
        "get_by_id",
        lambda self, detection_id: (
            detection if detection_id == "det-1" else None
        ),
    )

    c = client()

    detail = c.get("/api/v1/detections/det-1")
    listing = c.get("/api/v1/detections")

    assert detail.status_code == 200
    assert listing.status_code == 200

    for body in (
        detail.json(),
        listing.json()["items"][0],
    ):
        assert body["detection_id"] == "det-1"
        assert body["event_ids"] == ["evt-1"]
        assert body["reason"] == (
            f"Authentication failed: password={REDACTED}"
        )
        assert body["matched_fields"]["api_key"] == REDACTED
        assert body["matched_fields"]["message"] == (
            f"session={REDACTED}"
        )
        assert body["matched_fields"]["username"] == "tester"
        assert body["assessment"] == "suspicious_activity"


def test_incident_apis_redact_sensitive_values(monkeypatch):
    incident = deepcopy(INCIDENT)
    incident["title"] = "Incident password=incident-secret"
    incident["correlation_reasons"][0]["description"] = (
        "Related events with cookie=session-secret"
    )

    monkeypatch.setattr(
        FakeIncidents,
        "get_by_id",
        lambda self, incident_id: (
            incident if incident_id == "inc-1" else None
        ),
    )

    # Incident 목록 조회가 inc-1을 조회하도록 설정
    monkeypatch.setattr(
        FakeEngine,
        "connect",
        lambda self: FakeConnection(["inc-1"]),
    )

    c = client()

    detail = c.get("/api/v1/incidents/inc-1")
    listing = c.get("/api/v1/incidents")

    assert detail.status_code == 200
    assert listing.status_code == 200

    for body in (
        detail.json(),
        listing.json()["items"][0],
    ):
        assert body["incident_id"] == "inc-1"
        assert body["event_ids"] == ["evt-1"]
        assert body["detection_ids"] == ["det-1"]
        assert body["title"] == (
            f"Incident password={REDACTED}"
        )

        reason = body["correlation_reasons"][0]

        assert reason["reason_id"] == "reason-1"
        assert reason["event_ids"] == ["evt-1"]
        assert reason["description"] == (
            f"Related events with cookie={REDACTED}"
        )


def test_detection_and_incident_not_found():
    c = client()

    detection = c.get("/api/v1/detections/missing")
    incident = c.get("/api/v1/incidents/missing")

    assert detection.status_code == 404
    assert incident.status_code == 404


def test_timeline_and_attack_path_not_found_for_missing_incident():
    c = client()

    timeline = c.get("/api/v1/incidents/missing/timeline")
    attack_path = c.get("/api/v1/incidents/missing/attack-path")

    assert timeline.status_code == 404
    assert attack_path.status_code == 404


def test_attack_path_not_found_for_incident_without_path(monkeypatch):
    monkeypatch.setattr(
        FakePaths,
        "get_by_incident_id",
        lambda self, incident_id: None,
    )

    response = client().get(
        "/api/v1/incidents/inc-1/attack-path"
    )

    assert response.status_code == 404


def test_timeline_returns_integrity_error_for_missing_event(monkeypatch):
    monkeypatch.setattr(
        FakeEvents,
        "get_by_id",
        lambda self, event_id: None,
    )

    response = client().get(
        "/api/v1/incidents/inc-1/timeline"
    )

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "HTTP_ERROR"

def test_full_evidence_disabled_by_default_even_with_bearer(monkeypatch):
    monkeypatch.delenv("EVIDENCE_READ_TOKEN", raising=False)
    response = client().get(
        "/api/v1/events/evt-1/evidence",
        headers={"Authorization": "Bearer " + "x" * 40},
    )
    assert response.status_code == 503
    assert response.json()["error"]["message"] == "Evidence access is disabled"
    assert "record_locator" not in response.text
    assert "baseline-001" not in response.text


def test_full_evidence_rejects_unconfigured_or_invalid_token(monkeypatch):
    monkeypatch.setenv("EVIDENCE_READ_TOKEN", "short")
    assert client().get("/api/v1/events/evt-1/evidence").status_code == 503

    secret = "ci-test-only-" + "z" * 48
    monkeypatch.setenv("EVIDENCE_READ_TOKEN", secret)
    for headers in ({}, {"Authorization": "Basic " + secret},
                    {"Authorization": "Bearer " + "n" * 48}):
        denied = client().get("/api/v1/events/evt-1/evidence", headers=headers)
        assert denied.status_code == 401
        assert denied.headers["www-authenticate"] == "Bearer"
        assert secret not in denied.text
        assert "record_locator" not in denied.text


def test_full_evidence_configured_bearer_returns_redacted_payload(monkeypatch):
    secret = "ci-test-only-" + "q" * 48
    monkeypatch.setenv("EVIDENCE_READ_TOKEN", secret)
    result = client().get(
        "/api/v1/events/evt-1/evidence",
        headers={"Authorization": "Bearer " + secret},
    )
    assert result.status_code == 200
    assert result.headers["cache-control"] == "no-store"
    assert result.json()["redacted_raw_event"] == {"password": "[REDACTED]"}
    assert result.json()["raw_ref"]["source_id"] == "baseline-001-nginx"


def test_evidence_metadata_only_exposes_bounded_fields(monkeypatch):
    monkeypatch.delenv("EVIDENCE_READ_TOKEN", raising=False)
    result = client().get("/api/v1/events/evt-1/evidence/metadata")
    assert result.status_code == 200
    assert result.headers["cache-control"] == "no-store"
    assert result.json() == {
        "event_id": "evt-1",
        "source_type": "nginx",
        "has_raw_reference": True,
        "has_redacted_record": True,
        "redacted": True,
    }
    assert "raw_ref" not in result.json()
    assert "raw_event" not in result.text
    assert "record_locator" not in result.text
    assert "baseline-001" not in result.text
    assert client().get("/api/v1/events/missing/evidence/metadata").status_code == 404


def test_evidence_authorization_runs_before_db_read(monkeypatch):
    monkeypatch.delenv("EVIDENCE_READ_TOKEN", raising=False)

    def must_not_query(self, event_id):
        raise AssertionError("Database queried before authorization")

    monkeypatch.setattr(FakeEvents, "get_evidence_by_event_id", must_not_query)
    assert client().get("/api/v1/events/evt-1/evidence").status_code == 503


def test_timeline_sorts_mixed_fractional_utc_timestamps(monkeypatch):
    # Same instant with two supported representations must tie-break by ID.
    stamps = {
        "evt-z": "2026-10-14T12:48:02.200000Z",
        "evt-b": "2026-10-14T12:48:02Z",
        "evt-a": "2026-10-14T12:48:02.000000Z",
        "evt-c": "2026-10-14T12:48:02.010Z",
        "evt-next": "2026-10-14T12:48:03Z",
    }
    monkeypatch.setattr(FakeIncidents, "get_by_id",
                        lambda self, iid: dict(INCIDENT, event_ids=list(stamps)))
    monkeypatch.setattr(FakeEvents, "get_by_id",
                        lambda self, eid: dict(EVENT, event_id=eid, timestamp=stamps[eid]))
    response = client().get("/api/v1/incidents/inc-1/timeline")
    assert response.status_code == 200
    items = response.json()["items"]
    assert [item["event_id"] for item in items] == [
        "evt-a", "evt-b", "evt-c", "evt-z", "evt-next",
    ]
    assert all(item["observed_at"] == stamps[item["event_id"]] for item in items)


def test_timeline_invalid_stored_timestamp_is_integrity_error(monkeypatch):
    monkeypatch.setattr(FakeEvents, "get_by_id",
                        lambda self, eid: dict(EVENT, timestamp="invalid"))
    response = client().get("/api/v1/incidents/inc-1/timeline")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "HTTP_ERROR"


def test_evidence_rejects_non_ascii_or_ambiguous_authorization_before_read(monkeypatch):
    secret = "ci-test-only-" + "a" * 40
    monkeypatch.setenv("EVIDENCE_READ_TOKEN", secret)

    def must_not_query(self, event_id):
        raise AssertionError("Evidence queried before authorization")

    monkeypatch.setattr(FakeEvents, "get_evidence_by_event_id", must_not_query)
    good = ("Bearer " + secret).encode("ascii")
    malformed = (
        [(b"authorization", b"Bearer " + b"\xe9" * 40)],
        [(b"authorization", good), (b"authorization", good)],
        [(b"authorization", good), (b"authorization", b"Bearer " + b"n"*40)],
        [(b"authorization", good+b", "+good)],
        [(b"authorization", b"Bearer  "+secret.encode("ascii"))],
        [(b"authorization", good+b" ")],
        [(b"authorization", b"Bearer "+b"a"*513)],
    )
    c = client()
    for headers in malformed:
        response = c.get("/api/v1/events/evt-1/evidence", headers=headers)
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"
        assert response.headers["cache-control"] == "no-store"
        assert secret not in response.text


def test_evidence_invalid_config_fails_closed_before_read(monkeypatch):
    def must_not_query(self, event_id):
        raise AssertionError("Evidence queried with disabled configuration")

    monkeypatch.setattr(FakeEvents, "get_evidence_by_event_id", must_not_query)
    c = client()
    for secret in ("가"*40, "a"*32+" b", "a"*513, "a"*32+",", "a"*31):
        monkeypatch.setenv("EVIDENCE_READ_TOKEN", secret)
        response = c.get("/api/v1/events/evt-1/evidence")
        assert response.status_code == 503
        assert response.headers["cache-control"] == "no-store"
        assert response.json()["error"]["message"] == "Evidence access is disabled"


def test_evidence_reference_mismatch_never_returns_wrong_record(monkeypatch):
    secret = "ci-test-only-" + "a" * 40
    monkeypatch.setenv("EVIDENCE_READ_TOKEN", secret)
    wrong = dict(EVIDENCE, event_id="different-event", redacted_raw_event={"marker":"PRIVATE-WRONG-RECORD"})
    monkeypatch.setattr(FakeEvents, "get_evidence_by_event_id", lambda self, event_id: wrong)
    c = client()
    for suffix in ("", "/metadata"):
        response = c.get("/api/v1/events/evt-1/evidence"+suffix,
                         headers={"Authorization":"Bearer "+secret})
        assert response.status_code == 500
        assert response.headers["cache-control"] == "no-store"
        assert "PRIVATE-WRONG-RECORD" not in response.text
        assert "different-event" not in response.text


def test_api_no_store_on_local_views_and_handled_errors(monkeypatch):
    monkeypatch.delenv("EVIDENCE_READ_TOKEN", raising=False)
    c = client()
    for path, expected in (
        ("/events", 200), ("/events/evt-1", 200), ("/detections", 200),
        ("/incidents/inc-1", 200), ("/incidents/inc-1/timeline", 200),
        ("/incidents/inc-1/attack-path", 200),
        ("/events/evt-1/evidence/metadata", 200), ("/events/evt-1/evidence", 503),
        ("/events/missing", 404), ("/events?limit=101", 422),
        ("/not-a-route", 404),
    ):
        response = c.get("/api/v1"+path)
        assert response.status_code == expected
        assert response.headers["cache-control"] == "no-store"
    assert c.get("/openapi.json").status_code == 200


def test_event_time_conversion_overflow_is_client_error():
    c = client()
    for stamp in ("0001-01-01T00:00:00+01:00", "9999-12-31T23:59:59-01:00"):
        for field in ("from", "to"):
            response = c.get("/api/v1/events", params={field:stamp})
            assert response.status_code == 422
            assert response.headers["cache-control"] == "no-store"
            assert response.json()["error"]["message"] == f"Invalid {field} timestamp"


def test_result_page_empty_and_validation():
    c = client()
    for resource in ("detections", "incidents"):
        response = c.get(f"/api/v1/{resource}?limit=1&offset=1")
        assert response.status_code == 200
        assert response.json() == {"items": [], "total": 1, "limit": 1, "offset": 1}
        assert c.get(f"/api/v1/{resource}?limit=101").status_code == 422
        assert c.get(f"/api/v1/{resource}?offset=-1").status_code == 422


def test_timeline_batch_called_once_and_mismatched_reference_rejected(monkeypatch):
    calls = []
    def batch(self, ids):
        calls.append(list(ids))
        return {"evt-1": dict(EVENT, event_id="evt-other")}
    monkeypatch.setattr(FakeEvents, "get_timeline_events", batch)
    def forbidden(*args):
        raise AssertionError("per-Event detail lookup is not allowed")
    monkeypatch.setattr(FakeEvents, "get_by_id", forbidden)
    response = client().get("/api/v1/incidents/inc-1/timeline")
    assert calls == [["evt-1"]]
    assert response.status_code == 500
    assert response.headers["cache-control"] == "no-store"
    assert response.json()["error"]["message"] == "Incident references a mismatched Event"


def test_timeline_batch_order_is_not_output_order(monkeypatch):
    ids = ["evt-b", "evt-a"]
    monkeypatch.setattr(FakeIncidents, "get_by_id", lambda self, iid: dict(INCIDENT, event_ids=ids))
    calls = []
    def batch(self, requested):
        calls.append(list(requested))
        return {eid: dict(EVENT, event_id=eid) for eid in reversed(requested)}
    monkeypatch.setattr(FakeEvents, "get_timeline_events", batch)
    response = client().get("/api/v1/incidents/inc-1/timeline")
    assert calls == [ids]
    assert response.status_code == 200
    assert [item["event_id"] for item in response.json()["items"]] == ["evt-a", "evt-b"]


def test_detection_statistics_route_and_fixed_response():
    from sqlalchemy import create_engine
    from sqlalchemy.pool import StaticPool
    from app.repositories.result_repository import PostgresDetectionRepository

    # Private in-memory table with only the columns the aggregate may read.
    # PostgreSQL dialect and stored fixture behavior are checked separately.
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    try:
        with engine.begin() as conn:
            conn.exec_driver_sql("CREATE TABLE detections (rule_id TEXT, severity TEXT)")
        repos = SimpleNamespace(
            events=FakeEvents(), detections=PostgresDetectionRepository(engine),
            incidents=FakeIncidents(), attack_paths=FakePaths(), engine=engine,
        )
        with TestClient(create_app(repositories=repos)) as c:
            url = "/api/v1/statistics/detections"
            empty = c.get(url)
            assert empty.status_code == 200
            assert empty.headers["cache-control"] == "no-store"
            assert empty.json() == {
                "total": 0,
                "by_rule": [{"rule_id": k, "count": 0} for k in
                            ("DET-001", "DET-002", "DET-003", "DET-004", "other")],
                "by_severity": [{"severity": k, "count": 0} for k in
                                ("informational", "low", "medium", "high", "critical", "unknown")],
            }
            with engine.begin() as conn:
                conn.exec_driver_sql(
                    "INSERT INTO detections VALUES (?, ?)",
                    [("DET-001", "low"), ("DET-001", "high"),
                     ("DET-002", "critical"), ("DET-003", "informational"),
                     ("DET-004", "medium"), ("unregistered-private-rule", "low"),
                     ("unregistered-private-rule", None)],
                )
            response = c.get(url)
            assert response.status_code == 200
            body = response.json()
            assert body["total"] == 7
            assert {x["rule_id"]: x["count"] for x in body["by_rule"]} == {
                "DET-001": 2, "DET-002": 1, "DET-003": 1, "DET-004": 1, "other": 2,
            }
            assert {x["severity"]: x["count"] for x in body["by_severity"]} == {
                "informational": 1, "low": 2, "medium": 1, "high": 1,
                "critical": 1, "unknown": 1,
            }
            assert "unregistered-private-rule" not in response.text
            assert url in c.get("/openapi.json").json()["paths"]
    finally:
        engine.dispose()


def test_detection_statistics_rejects_inconsistent_projection():
    from pydantic import ValidationError
    import pytest
    from app.api.schemas import DetectionStatistics

    valid = {
        "total": 0,
        "by_rule": [{"rule_id": k, "count": 0} for k in
                    ("DET-001", "DET-002", "DET-003", "DET-004", "other")],
        "by_severity": [{"severity": k, "count": 0} for k in
                        ("informational", "low", "medium", "high", "critical", "unknown")],
    }
    DetectionStatistics.model_validate(valid)
    for invalid in (
        {**valid, "total": 1},
        {**valid, "by_rule": valid["by_rule"][:-1]},
        {**valid, "by_severity": list(reversed(valid["by_severity"]))},
        {**valid, "total": True},
        {**valid, "reason": "not a count"},
    ):
        with pytest.raises(ValidationError):
            DetectionStatistics.model_validate(invalid)


def test_result_filter_api_validation_and_forwarding(monkeypatch):
    calls = []

    def detections(self, *, limit, offset, **filters):
        calls.append(("detections", limit, offset, filters))
        return [], 0

    def incidents(self, *, limit, offset, **filters):
        calls.append(("incidents", limit, offset, filters))
        return [], 0

    monkeypatch.setattr(FakeDetections, "list_page", detections)
    monkeypatch.setattr(FakeIncidents, "list_page", incidents)
    c = client()
    for url in (
        "/api/v1/detections?rule_id=DET-002&severity=high&limit=5&offset=5",
        "/api/v1/incidents?severity=unknown&status=candidate",
        "/api/v1/detections?rule_id=other",
        "/api/v1/incidents",
    ):
        response = c.get(url)
        assert response.status_code == 200
        assert response.json()["total"] == 0
    assert calls == [
        ("detections", 5, 5, {"rule_id": "DET-002", "severity": "high"}),
        ("incidents", 20, 0, {"severity": "unknown", "status": "candidate"}),
        ("detections", 20, 0, {"rule_id": "other"}),
        ("incidents", 20, 0, {}),
    ]
    for url in (
        "/api/v1/detections?rule_id=unregistered",
        "/api/v1/detections?severity=unknown",
        "/api/v1/detections?severity=HIGH",
        "/api/v1/incidents?severity=",
        "/api/v1/incidents?status=confirmed",
    ):
        assert c.get(url).status_code == 422
    assert len(calls) == 4


def test_controlled_display_routes_do_not_forward_free_text(monkeypatch):
    detection = deepcopy(DETECTION)
    detection.update(rule_id="DET-003", rule_version="0.1.0",
                     detection_type="suspicious_host_activity",
                     reason="arbitrary-private-text",
                     matched_fields={"indicator": "reviewed_service_shell_execution",
                                     "successful_exec": True, "service_identity_matched": True,
                                     "private": "do-not-display"})
    incident = deepcopy(INCIDENT)
    incident["title"] = "Review candidate: Recon, Web, Host and Outbound observations"
    incident["correlation_reasons"][0]["description"] = "unclassified-private-description"
    monkeypatch.setattr(FakeDetections, "get_by_id", lambda self, identity: detection if identity == "det-1" else None)
    monkeypatch.setattr(FakeIncidents, "get_by_id", lambda self, identity: incident if identity == "inc-1" else None)
    c = client()
    d = c.get("/api/v1/detections/det-1/display")
    assert d.status_code == 200
    assert d.json() == {"detection_id": "det-1", "basis_code": "host",
                        "unique_dst_port_count": None, "observed_span_seconds": None,
                        "time_window_seconds": None}
    i = c.get("/api/v1/incidents/inc-1/display")
    assert i.status_code == 200
    assert i.json() == {"incident_id": "inc-1", "title_code": "full_scenario",
                        "reasons": [{"reason_id": "reason-1", "reason_code": None}]}
    assert "private" not in d.text and "private" not in i.text
    assert d.headers["cache-control"] == "no-store"
    assert c.get("/api/v1/detections/missing/display").status_code == 404
    assert c.get("/api/v1/incidents/missing/display").status_code == 404
    detection["matched_fields"]["successful_exec"] = 1
    assert c.get("/api/v1/detections/det-1/display").json()["basis_code"] is None
    incident["title"] += " private"
    assert c.get("/api/v1/incidents/inc-1/display").json()["title_code"] is None


def test_controlled_recon_metrics_and_reason_exact_match():
    from app.api.result_display import detection_display, incident_display
    from app.api.schemas import DetectionDisplay, IncidentDisplay

    d = dict(DETECTION, rule_id="DET-001", rule_version="0.1.0",
             detection_type="network_recon", event_ids=["a", "b", "c", "d"],
             matched_fields={"indicator": "distinct_tcp_destination_port_fanout",
                             "unique_dst_port_count": 4, "observed_span_seconds": 5.0,
                             "time_window_seconds": 10.0})
    assert DetectionDisplay.model_validate(detection_display(d)).basis_code == "recon"
    for value in (True, -1, float("nan"), float("inf"), 11, 10**1000):
        changed = deepcopy(d)
        changed["matched_fields"]["observed_span_seconds"] = value
        assert detection_display(changed)["basis_code"] is None
    i = deepcopy(INCIDENT)
    i["correlation_reasons"][0]["description"] = (
        "[inferred] 검토된 단일 Run의 요청-프로세스 연결 근거와 탐지 결과를 "
        "재검사하여 Web 이후 Host 관측 연관 후보를 구성함. "
        "공격 인과관계와 침해 성공은 확정하지 않음."
    )
    assert IncidentDisplay.model_validate(incident_display(i)).reasons[0].reason_code == "web_host"
    i["correlation_reasons"][0]["description"] += " extra"
    assert incident_display(i)["reasons"][0]["reason_code"] is None


def test_controlled_event_display_excludes_private_fields(monkeypatch):
    record = deepcopy(EVENT)
    record.update(host="private-host", user="private-user", process="private-process")
    record["http"]["url_path"] = "/private-path"
    monkeypatch.setattr(FakeEvents, "get_by_id", lambda self, identity: record if identity == "evt-1" else None)
    c = client()
    response = c.get("/api/v1/events/evt-1/display")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.json() == {
        "event_id": "evt-1", "timestamp": EVENT["timestamp"],
        "source_type": "nginx", "event_category": "web",
        "action_code": "http_request", "http_method": "GET", "http_status": 200,
    }
    assert "private" not in response.text and "192.0.2.10" not in response.text
    record["http"].update(method="private-method", status_code=True)
    result = c.get("/api/v1/events/evt-1/display").json()
    assert result["http_method"] is None and result["http_status"] is None
    record["event_action"] = "private-action"
    assert c.get("/api/v1/events/evt-1/display").json()["action_code"] is None
    assert c.get("/api/v1/events/missing/display").status_code == 404
    record["event_id"] = "other"
    assert c.get("/api/v1/events/evt-1/display").status_code == 500


def test_controlled_event_action_requires_matching_source_and_category():
    from app.api.result_display import event_display
    for source, category, action, expected in (
        ("suricata", "network", "flow", "flow"),
        ("suricata", "network", "suricata_alert", "suricata_alert"),
        ("auditd", "host", "process_exec", "process_exec"),
        ("auditd", "host", "process_execution", "process_exec"),
        ("nginx", "network", "http_request", None),
        ("suricata", "host", "process_exec", None),
    ):
        record = dict(EVENT, source_type=source, event_category=category, event_action=action)
        display = event_display(record)
        assert display["action_code"] == expected
        assert display["http_method"] is None and display["http_status"] is None


def test_event_and_detection_detail_reject_wrong_repository_identity(monkeypatch):
    wrong_event = dict(EVENT, event_id="evt-other", host="PRIVATE-WRONG-RECORD")
    wrong_detection = dict(DETECTION, detection_id="det-other",
                           reason="PRIVATE-WRONG-RECORD")
    monkeypatch.setattr(FakeEvents, "get_by_id", lambda self, eid: wrong_event)
    monkeypatch.setattr(FakeDetections, "get_by_id", lambda self, did: wrong_detection)
    c = client()
    for path, kind, wrong_id in (
        ("/events/evt-1", "Event", "evt-other"),
        ("/events/evt-1/display", "Event", "evt-other"),
        ("/detections/det-1", "Detection", "det-other"),
        ("/detections/det-1/display", "Detection", "det-other"),
    ):
        response = c.get("/api/v1" + path)
        assert response.status_code == 500
        assert response.json() == {"error": {"code": "HTTP_ERROR",
                                             "message": f"{kind} reference mismatch"}}
        assert response.headers["cache-control"] == "no-store"
        assert "PRIVATE-WRONG-RECORD" not in response.text
        assert wrong_id not in response.text


def test_incident_identity_rejected_before_related_queries(monkeypatch):
    wrong = dict(INCIDENT, incident_id="inc-other", title="PRIVATE-WRONG-RECORD")
    monkeypatch.setattr(FakeIncidents, "get_by_id", lambda self, iid: wrong)

    def forbidden(*args):
        raise AssertionError("Related repository queried for wrong Incident")

    monkeypatch.setattr(FakeEvents, "get_timeline_events", forbidden)
    monkeypatch.setattr(FakePaths, "get_by_incident_id", forbidden)
    c = client()
    for suffix in ("", "/display", "/timeline", "/attack-path"):
        response = c.get("/api/v1/incidents/inc-1" + suffix)
        assert response.status_code == 500
        assert response.json() == {"error": {"code": "HTTP_ERROR",
                                             "message": "Incident reference mismatch"}}
        assert response.headers["cache-control"] == "no-store"
        assert "PRIVATE-WRONG-RECORD" not in response.text
        assert "inc-other" not in response.text


def test_attack_path_rejects_wrong_repository_identity(monkeypatch):
    wrong = deepcopy(PATH)
    wrong["incident_id"] = "inc-other"
    wrong["nodes"][0]["label"] = "PRIVATE-WRONG-RECORD"
    monkeypatch.setattr(FakePaths, "get_by_incident_id", lambda self, iid: wrong)
    response = client().get("/api/v1/incidents/inc-1/attack-path")
    assert response.status_code == 500
    assert response.json() == {"error": {"code": "HTTP_ERROR",
                                         "message": "Attack Path reference mismatch"}}
    assert response.headers["cache-control"] == "no-store"
    assert "PRIVATE-WRONG-RECORD" not in response.text
    assert "inc-other" not in response.text


def test_list_offset_bounds_precede_repository_queries(monkeypatch):
    calls = []

    def events(self, *, filters, limit, offset):
        calls.append(("events", offset))
        return [], 0

    def detections(self, *, limit, offset):
        calls.append(("detections", offset))
        return [], 0

    def incidents(self, *, limit, offset):
        calls.append(("incidents", offset))
        return [], 0

    monkeypatch.setattr(FakeEvents, "list_events", events)
    monkeypatch.setattr(FakeDetections, "list_page", detections)
    monkeypatch.setattr(FakeIncidents, "list_page", incidents)
    c = client()
    for resource in ("events", "detections", "incidents"):
        for offset in (-1, 2_147_483_648, 10**30):
            response = c.get(f"/api/v1/{resource}", params={"offset": offset})
            assert response.status_code == 422
            assert response.headers["cache-control"] == "no-store"
        for offset in (0, 2_147_483_647):
            response = c.get(f"/api/v1/{resource}", params={"offset": offset})
            assert response.status_code == 200
            assert response.json()["offset"] == offset
    assert calls == [(resource, offset)
                     for resource in ("events", "detections", "incidents")
                     for offset in (0, 2_147_483_647)]


def test_unexpected_repository_failure_returns_generic_no_store_json(monkeypatch):
    def broken(self, identity):
        raise RuntimeError("PRIVATE-REPOSITORY-FAILURE")

    monkeypatch.setattr(FakeEvents, "get_by_id", broken)
    with TestClient(client().app, raise_server_exceptions=False) as c:
        response = c.get("/api/v1/events/evt-1")
        assert response.status_code == 500
        assert response.headers["cache-control"] == "no-store"
        assert response.json() == {"error": {"code": "HTTP_ERROR",
                                             "message": "Internal server error"}}
        assert "PRIVATE-REPOSITORY-FAILURE" not in response.text
        assert c.get("/api/v1/detections/det-1").status_code == 200


def test_invalid_response_model_returns_generic_no_store_json(monkeypatch):
    wrong = dict(EVENT, source_type="PRIVATE-INVALID-SOURCE")
    monkeypatch.setattr(FakeEvents, "get_by_id", lambda self, identity: wrong)
    with TestClient(client().app, raise_server_exceptions=False) as c:
        response = c.get("/api/v1/events/evt-1")
        assert response.status_code == 500
        assert response.headers["cache-control"] == "no-store"
        assert response.json() == {"error": {"code": "HTTP_ERROR",
                                             "message": "Internal server error"}}
        assert "PRIVATE-INVALID-SOURCE" not in response.text


def test_duplicate_scalar_query_parameters_rejected_before_repository_read(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Duplicate scalar parameters reached repository")

    monkeypatch.setattr(FakeEvents, "list_events", forbidden)
    monkeypatch.setattr(FakeDetections, "list_page", forbidden)
    monkeypatch.setattr(FakeIncidents, "list_page", forbidden)
    groups = {
        "events": {"source_type": "nginx", "from": "2026-10-14T00:00:00Z",
                   "to": "2026-10-15T00:00:00Z", "src_ip": "192.0.2.10",
                   "limit": "20", "offset": "0"},
        "detections": {"rule_id": "DET-002", "severity": "high", "limit": "20", "offset": "0"},
        "incidents": {"severity": "unknown", "status": "candidate", "limit": "20", "offset": "0"},
    }
    with client() as c:
        for resource, fields in groups.items():
            for name, value in fields.items():
                response = c.get(f"/api/v1/{resource}", params=[(name, value), (name, value)])
                assert response.status_code == 422
                assert response.headers["cache-control"] == "no-store"
                assert response.json() == {"error": {"code": "HTTP_ERROR",
                                                      "message": "Duplicate request parameters"}}
        # A percent-encoded name is the same decoded query key. Do not echo
        # rejected values, even when one value would be individually valid.
        for path in ("/events?%6cimit=1&limit=20",
                     "/events?src_ip=PRIVATE-INVALID&src_ip=192.0.2.10",
                     "/detections?rule_id=DET-001&rule_id=DET-002",
                     "/incidents?status=closed&status=candidate"):
            response = c.get("/api/v1" + path)
            assert response.status_code == 422
            assert response.headers["cache-control"] == "no-store"
            assert "PRIVATE-INVALID" not in response.text


def test_single_scalar_and_unknown_query_behavior_preserved():
    with client() as c:
        for resource in ("events", "detections", "incidents"):
            baseline = c.get(f"/api/v1/{resource}?limit=1&offset=0")
            extra = c.get(f"/api/v1/{resource}?limit=1&offset=0&unused=a&unused=b")
            assert baseline.status_code == extra.status_code == 200
            assert baseline.json() == extra.json()
