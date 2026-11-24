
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

    def get_evidence_by_event_id(self, event_id):
        return EVIDENCE if event_id == "evt-1" else None


class FakeDetections:
    def get_by_id(self, detection_id):
        return DETECTION if detection_id == "det-1" else None


class FakeIncidents:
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


def test_timeline_attack_path_and_evidence():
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
                f"/api/v1/events/{event_id}/evidence"
            )

            assert edge_evidence.status_code == 200
            assert edge_evidence.json()["event_id"] == event_id
            assert edge_evidence.json()["raw_ref"]["record_locator"]

    # Evidence API의 반환 데이터 및 마스킹 확인
    evidence = c.get("/api/v1/events/evt-1/evidence")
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


def test_evidence_not_found_returns_404():
    response = client().get(
        "/api/v1/events/missing/evidence"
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
