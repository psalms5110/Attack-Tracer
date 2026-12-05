
"""Read-only v1 API routes."""
import ipaddress
from datetime import datetime, timezone
from typing import Literal

from app.normalizers.sanitization import sanitize_data
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response

from app.api.dependencies import ApiRepositories, get_repositories
from app.api.evidence_access import require_evidence_access
from app.api.result_display import detection_display, incident_display, event_display
from app.api.schemas import (
    AttackPathView,
    DetectionView,
    DetectionDisplay,
    IncidentDisplay,
    DetectionStatistics,
    ErrorResponse,
    EventView,
    EventDisplay,
    EvidenceView,
    EvidenceMetadataView,
    IncidentView,
    Page,
    TimelineView,
)
from app.repositories.event_repository import EventFilters


router = APIRouter(prefix="/api/v1")

# Explicit signed 32-bit bound; keep client and SQL parameter ranges portable.
MAX_PAGE_OFFSET = 2_147_483_647


# ---------------------------------------------------------------------
# Common Error Responses
# ---------------------------------------------------------------------

ERROR_404_RESPONSE = {
    "model": ErrorResponse,
    "description": "Resource not found",
}

ERROR_422_RESPONSE = {
    "model": ErrorResponse,
    "description": "Request validation or parameter validation failed",
}


def _reject_duplicate_query_values(request: Request, names: tuple[str, ...]) -> None:
    """Do not silently choose between multiple values for a scalar filter."""
    if any(len(request.query_params.getlist(name)) > 1 for name in names):
        raise HTTPException(422, "Duplicate request parameters")


def _not_found() -> HTTPException:
    return HTTPException(status_code=404, detail="Resource not found")


def _require_record_identity(record: dict, key: str, requested: str, kind: str) -> None:
    """Reject a wrong repository record before projecting or following references."""
    if record.get(key) != requested:
        raise HTTPException(500, f"{kind} reference mismatch")


# ---------------------------------------------------------------------
# Event Helpers
# ---------------------------------------------------------------------

def _event_view(record: dict) -> dict:
    raw_http = record.get("http")
    http = None

    if raw_http is not None:
        # EventView permits only the three fields declared by its JSON Schema.
        http = {
            "method": raw_http.get("method"),
            "url_path": raw_http.get("url_path"),
            "status_code": raw_http.get("status_code"),
        }

    return {
        "schema_version": record["schema_version"],
        "event_id": record["event_id"],
        "timestamp": record["timestamp"],
        "source_type": record["source_type"],
        "event_category": record["event_category"],
        "event_action": record["event_action"],
        "host": record.get("host"),
        "user": record.get("user"),
        "process": record.get("process"),
        "src_ip": record.get("src_ip"),
        "src_port": record.get("src_port"),
        "dst_ip": record.get("dst_ip"),
        "dst_port": record.get("dst_port"),
        "http": http,
    }


def _parse_time(value: str | None, field: str) -> datetime | None:
    if value is None:
        return None

    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise HTTPException(422, f"Invalid {field} timestamp") from exc

    if parsed.tzinfo is None:
        raise HTTPException(422, f"{field} must include a timezone")

    try:
        return parsed.astimezone(timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise HTTPException(422, f"Invalid {field} timestamp") from exc


# ---------------------------------------------------------------------
# Event APIs
# ---------------------------------------------------------------------

@router.get(
    "/events",
    response_model=Page[EventView],
    responses={
        422: ERROR_422_RESPONSE,
    },
)
def list_events(
    request: Request,
    source_type: Literal["nginx", "suricata", "auditd"] | None = None,
    from_: str | None = Query(default=None, alias="from"),
    to: str | None = None,
    src_ip: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=MAX_PAGE_OFFSET),
    repos: ApiRepositories = Depends(get_repositories),
):
    _reject_duplicate_query_values(request, ("source_type", "from", "to", "src_ip", "limit", "offset"))
    timestamp_from = _parse_time(from_, "from")
    timestamp_to = _parse_time(to, "to")

    if timestamp_from and timestamp_to and timestamp_from > timestamp_to:
        raise HTTPException(422, "from must not be later than to")

    if src_ip is not None:
        try:
            ipaddress.ip_address(src_ip)
        except ValueError as exc:
            raise HTTPException(
                422, "src_ip must be a valid IP address"
            ) from exc

    records, total = repos.events.list_events(
        filters=EventFilters(
            source_type=source_type,
            timestamp_from=timestamp_from,
            timestamp_to=timestamp_to,
            src_ip=src_ip,
        ),
        limit=limit,
        offset=offset,
    )

    return {
        "items": [_event_view(item) for item in records],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get(
    "/events/{event_id}",
    response_model=EventView,
    responses={
        404: ERROR_404_RESPONSE,
        422: ERROR_422_RESPONSE,
    },
)
def get_event(
    event_id: str,
    repos: ApiRepositories = Depends(get_repositories),
):
    record = repos.events.get_by_id(event_id)

    if record is None:
        raise _not_found()
    _require_record_identity(record, "event_id", event_id, "Event")

    return _event_view(record)


# ---------------------------------------------------------------------
# Controlled Event detail
# ---------------------------------------------------------------------

@router.get("/events/{event_id}/display", response_model=EventDisplay)
def get_event_display(
    event_id: str,
    repos: ApiRepositories = Depends(get_repositories),
):
    record = repos.events.get_by_id(event_id)
    if record is None:
        raise _not_found()
    _require_record_identity(record, "event_id", event_id, "Event")
    return event_display(record)


# ---------------------------------------------------------------------
# Detection APIs
# ---------------------------------------------------------------------

@router.get(
    "/detections",
    response_model=Page[DetectionView],
    responses={
        422: ERROR_422_RESPONSE,
    },
)
def list_detections(
    request: Request,
    rule_id: Literal["DET-001", "DET-002", "DET-003", "DET-004", "other"] | None = None,
    severity: Literal["informational", "low", "medium", "high", "critical"] | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=MAX_PAGE_OFFSET),
    repos: ApiRepositories = Depends(get_repositories),
):
    _reject_duplicate_query_values(request, ("rule_id", "severity", "limit", "offset"))
    filters = {key: value for key, value in {"rule_id": rule_id, "severity": severity}.items()
               if value is not None}
    records, total = repos.detections.list_page(limit=limit, offset=offset, **filters)
    items = [sanitize_data(record) for record in records]

    return {
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get(
    "/detections/{detection_id}",
    response_model=DetectionView,
    responses={
        404: ERROR_404_RESPONSE,
        422: ERROR_422_RESPONSE,
    },
)
def get_detection(
    detection_id: str,
    repos: ApiRepositories = Depends(get_repositories),
):
    record = repos.detections.get_by_id(detection_id)

    if record is None:
        raise _not_found()
    _require_record_identity(record, "detection_id", detection_id, "Detection")

    return sanitize_data(record)


# ---------------------------------------------------------------------
# Controlled display projections (no arbitrary stored text)
# ---------------------------------------------------------------------

@router.get("/detections/{detection_id}/display", response_model=DetectionDisplay)
def get_detection_display(
    detection_id: str,
    repos: ApiRepositories = Depends(get_repositories),
):
    record = repos.detections.get_by_id(detection_id)
    if record is None:
        raise _not_found()
    _require_record_identity(record, "detection_id", detection_id, "Detection")
    return detection_display(record)


@router.get("/incidents/{incident_id}/display", response_model=IncidentDisplay)
def get_incident_display(
    incident_id: str,
    repos: ApiRepositories = Depends(get_repositories),
):
    record = repos.incidents.get_by_id(incident_id)
    if record is None:
        raise _not_found()
    _require_record_identity(record, "incident_id", incident_id, "Incident")
    return incident_display(record)


# ---------------------------------------------------------------------
# Aggregate APIs (read-only stored record counts)
# ---------------------------------------------------------------------

@router.get(
    "/statistics/detections",
    response_model=DetectionStatistics,
)
def get_detection_statistics(
    repos: ApiRepositories = Depends(get_repositories),
):
    return repos.detections.statistics()


# ---------------------------------------------------------------------
# Incident APIs
# ---------------------------------------------------------------------

@router.get(
    "/incidents",
    response_model=Page[IncidentView],
    responses={
        422: ERROR_422_RESPONSE,
    },
)
def list_incidents(
    request: Request,
    severity: Literal["informational", "low", "medium", "high", "critical", "unknown"] | None = None,
    status: Literal["candidate", "under_review", "closed"] | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=MAX_PAGE_OFFSET),
    repos: ApiRepositories = Depends(get_repositories),
):
    _reject_duplicate_query_values(request, ("severity", "status", "limit", "offset"))
    filters = {key: value for key, value in {"severity": severity, "status": status}.items()
               if value is not None}
    records, total = repos.incidents.list_page(limit=limit, offset=offset, **filters)
    items = [sanitize_data(record) for record in records]

    return {
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get(
    "/incidents/{incident_id}",
    response_model=IncidentView,
    responses={
        404: ERROR_404_RESPONSE,
        422: ERROR_422_RESPONSE,
    },
)
def get_incident(
    incident_id: str,
    repos: ApiRepositories = Depends(get_repositories),
):
    record = repos.incidents.get_by_id(incident_id)

    if record is None:
        raise _not_found()
    _require_record_identity(record, "incident_id", incident_id, "Incident")

    return sanitize_data(record)


# ---------------------------------------------------------------------
# Incident Timeline API
# ---------------------------------------------------------------------

@router.get(
    "/incidents/{incident_id}/timeline",
    response_model=TimelineView,
    responses={
        404: ERROR_404_RESPONSE,
        422: ERROR_422_RESPONSE,
    },
)
def get_timeline(
    incident_id: str,
    repos: ApiRepositories = Depends(get_repositories),
):
    incident = repos.incidents.get_by_id(incident_id)

    if incident is None:
        raise _not_found()
    _require_record_identity(incident, "incident_id", incident_id, "Incident")

    items = []
    events = repos.events.get_timeline_events(incident["event_ids"])

    for event_id in incident["event_ids"]:
        event = events.get(event_id)

        if event is None:
            # A broken stored reference is an integrity error, not an empty timeline.
            raise HTTPException(
                500,
                "Incident references a missing Event",
            )

        if event.get("event_id") != event_id:
            raise HTTPException(500, "Incident references a mismatched Event")

        items.append({
            "event_id": event_id,
            "observed_at": event["timestamp"],
            # API contract defines label but not its source field.
            # Use the existing Event action without inventing a new label.
            "label": event["event_action"],
            "event_category": event["event_category"],
        })

    # UTC strings can have optional fractional seconds: ".200000Z"
    # sorts before "Z" lexically, despite being later in the same second.
    def timeline_key(item):
        try:
            stamp = item["observed_at"]
            if not isinstance(stamp, str) or not stamp.endswith("Z"):
                raise ValueError("expected UTC timestamp")
            parsed = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                raise ValueError("expected timezone-aware timestamp")
        except (ValueError, TypeError) as exc:
            raise HTTPException(500, "Incident references an invalid Event timestamp") from exc
        return parsed, item["event_id"]

    items.sort(key=timeline_key)

    return {
        "incident_id": incident_id,
        "items": items,
    }


# ---------------------------------------------------------------------
# Incident Attack Path API
# ---------------------------------------------------------------------

@router.get(
    "/incidents/{incident_id}/attack-path",
    response_model=AttackPathView,
    responses={
        404: ERROR_404_RESPONSE,
        422: ERROR_422_RESPONSE,
    },
)
def get_attack_path(
    incident_id: str,
    repos: ApiRepositories = Depends(get_repositories),
):
    incident = repos.incidents.get_by_id(incident_id)

    if incident is None:
        raise _not_found()
    _require_record_identity(incident, "incident_id", incident_id, "Incident")

    path = repos.attack_paths.get_by_incident_id(incident_id)

    if path is None:
        raise _not_found()
    _require_record_identity(path, "incident_id", incident_id, "Attack Path")

    return path


# ---------------------------------------------------------------------
# Evidence Metadata — safe projection for the Local Event preview
# ---------------------------------------------------------------------

@router.get(
    "/events/{event_id}/evidence/metadata",
    response_model=EvidenceMetadataView,
    responses={
        404: ERROR_404_RESPONSE,
        422: ERROR_422_RESPONSE,
    },
)
def get_evidence_metadata(
    event_id: str,
    response: Response,
    repos: ApiRepositories = Depends(get_repositories),
):
    # No raw_ref keys or values, redacted_raw_event content, record
    # locator, or arbitrary log fields leave this endpoint.
    evidence = repos.events.get_evidence_by_event_id(event_id)
    if evidence is None:
        raise _not_found()
    _require_record_identity(evidence, "event_id", event_id, "Evidence")
    response.headers["Cache-Control"] = "no-store"
    return {
        "event_id": event_id,
        "source_type": evidence["source_type"],
        "has_raw_reference": bool(evidence["raw_ref"]),
        "has_redacted_record": evidence["redacted_raw_event"] is not None,
        "redacted": evidence["redacted"],
    }


# ---------------------------------------------------------------------
# Event Evidence API
# ---------------------------------------------------------------------

@router.get(
    "/events/{event_id}/evidence",
    response_model=EvidenceView,
    responses={
        401: {
            "model": ErrorResponse,
            "description": "Evidence authorization required",
            "headers": {
                "WWW-Authenticate": {
                    "schema": {"type": "string"},
                    "description": "Bearer authentication challenge",
                }
            },
        },
        404: ERROR_404_RESPONSE,
        422: ERROR_422_RESPONSE,
        503: {
            "model": ErrorResponse,
            "description": "Evidence access is disabled",
        },
    },
)
def get_evidence(
    event_id: str,
    response: Response,
    _access: None = Depends(require_evidence_access),
    repos: ApiRepositories = Depends(get_repositories),
):
    # This route returns potentially sensitive raw_ref and sanitized raw_event.
    # A shared token is a temporary development gate, not user-level RBAC.
    evidence = repos.events.get_evidence_by_event_id(event_id)

    if evidence is None:
        raise _not_found()
    _require_record_identity(evidence, "event_id", event_id, "Evidence")

    response.headers["Cache-Control"] = "no-store"
    return evidence
