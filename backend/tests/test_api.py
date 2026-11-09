"""API contract tests using injected repositories (no PostgreSQL required)."""
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.main import create_app


EVENT = {
    "schema_version": "0.1.0", "event_id": "evt-1",
    "timestamp": "2026-10-14T12:48:02Z", "source_type": "nginx",
    "event_category": "web", "event_action": "http_request",
    "host": None, "user": None, "process": None,
    "src_ip": "192.0.2.10", "src_port": None,
    "dst_ip": None, "dst_port": 80,
    "http": {"method": "GET", "url_path": "/", "status_code": 200},
    "source_fields": {"private": "not exposed"},
    "raw_ref": {"source_id": "src-1", "record_locator": "line-1"},
    "raw_event": {"password": "secret"},
}
DETECTION = {
    "schema_version": "0.1.0", "detection_id": "det-1",
    "rule_id": "rule-1", "rule_version": "1",
    "detected_at": "2026-10-14T12:49:02Z",
    "detection_type": "test", "severity": "low", "confidence": None,
    "reason": "test reason", "event_ids": ["evt-1"],
    "matched_fields": {}, "assessment": "suspicious_activity",
}
INCIDENT = {
    "schema_version": "0.1.0", "incident_id": "inc-1",
    "title": "Test incident", "status": "candidate",
    "start_time": "2026-10-14T12:48:02Z",
    "end_time": "2026-10-14T12:49:02Z",
    "severity": None, "confidence": None,
    "event_ids": ["evt-1"], "detection_ids": ["det-1"],
    "correlation_reasons": [],
}
PATH = {
    "incident_id": "inc-1",
    "nodes": [{"node_id": "n1", "entity_type": "ip", "label": "192.0.2.10"}],
    "edges": [],
}
EVIDENCE = {
    "event_id": "evt-1", "source_type": "nginx",
    "raw_ref": {"source_id": "src-1", "record_locator": "line-1"},
    "redacted_raw_event": {"password": "[REDACTED]"}, "redacted": True,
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
        events=FakeEvents(), detections=FakeDetections(),
        incidents=FakeIncidents(), attack_paths=FakePaths(),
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
    response = c.get("/api/v1/events?limit=10&offset=0&src_ip=192.0.2.10")
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert c.get("/api/v1/events?limit=101").status_code == 422
    assert c.get("/api/v1/events?src_ip=not-an-ip").status_code == 422


def test_detection_and_incident_detail():
    c = client()
    assert c.get("/api/v1/detections/det-1").json()["event_ids"] == ["evt-1"]
    assert c.get("/api/v1/incidents/inc-1").json()["detection_ids"] == ["det-1"]


def test_timeline_attack_path_and_evidence():
    c = client()
    timeline = c.get("/api/v1/incidents/inc-1/timeline").json()
    assert timeline["items"][0]["label"] == "http_request"
    assert c.get("/api/v1/incidents/inc-1/attack-path").status_code == 200
    evidence = c.get("/api/v1/events/evt-1/evidence").json()
    assert evidence["redacted"] is True


def test_not_found_error_contract():
    response = client().get("/api/v1/events/missing")
    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "NOT_FOUND", "message": "Resource not found"}
    }


def test_openapi_document_is_available():
    response = client().get("/openapi.json")
    assert response.status_code == 200
    assert "/api/v1/events" in response.json()["paths"]
