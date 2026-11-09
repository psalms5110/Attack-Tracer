"""Pydantic response models matching docs/specs v0.1.0."""
from typing import Any, Generic, Literal, TypeVar
from pydantic import BaseModel, ConfigDict, Field, confloat, constr


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


NonEmpty = constr(min_length=1)
Confidence = confloat(ge=0, le=1)


class HttpSummary(StrictModel):
    method: str | None
    url_path: str | None
    status_code: int | None = Field(default=None, ge=100, le=599)


class EventView(StrictModel):
    schema_version: Literal["0.1.0"]
    event_id: NonEmpty
    timestamp: str
    source_type: Literal["nginx", "suricata", "auditd"]
    event_category: Literal["web", "network", "host", "authentication"]
    event_action: NonEmpty
    host: NonEmpty | None
    user: NonEmpty | None
    process: NonEmpty | None
    src_ip: NonEmpty | None
    src_port: int | None = Field(ge=0, le=65535)
    dst_ip: NonEmpty | None
    dst_port: int | None = Field(ge=0, le=65535)
    http: HttpSummary | None


class DetectionView(StrictModel):
    schema_version: Literal["0.1.0"]
    detection_id: NonEmpty
    rule_id: NonEmpty
    rule_version: NonEmpty
    detected_at: str
    detection_type: NonEmpty
    severity: Literal["informational", "low", "medium", "high", "critical"]
    confidence: Confidence | None
    reason: NonEmpty
    event_ids: list[NonEmpty] = Field(min_length=1)
    matched_fields: dict[str, Any]
    assessment: Literal[
        "suspicious_activity", "attack_attempt", "confirmed_activity"
    ]


class CorrelationReason(StrictModel):
    reason_id: NonEmpty
    description: NonEmpty
    event_ids: list[NonEmpty] = Field(min_length=1)


class IncidentView(StrictModel):
    schema_version: Literal["0.1.0"]
    incident_id: NonEmpty
    title: NonEmpty
    status: Literal["candidate", "under_review", "closed"]
    start_time: str
    end_time: str
    severity: Literal[
        "informational", "low", "medium", "high", "critical"
    ] | None
    confidence: Confidence | None
    event_ids: list[NonEmpty] = Field(min_length=1)
    detection_ids: list[NonEmpty]
    correlation_reasons: list[CorrelationReason]


T = TypeVar('T')


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int = Field(ge=0)
    limit: int = Field(ge=1, le=100)
    offset: int = Field(ge=0)


class TimelineItem(StrictModel):
    event_id: NonEmpty
    observed_at: str
    label: NonEmpty
    event_category: Literal["web", "network", "host", "authentication"]


class TimelineView(StrictModel):
    incident_id: NonEmpty
    items: list[TimelineItem]


class AttackPathNode(StrictModel):
    node_id: NonEmpty
    entity_type: NonEmpty
    label: NonEmpty


class AttackPathEdge(StrictModel):
    edge_id: NonEmpty
    from_node: NonEmpty
    to_node: NonEmpty
    relation: NonEmpty
    evidence_kind: Literal["observed", "inferred"]
    event_ids: list[NonEmpty] = Field(min_length=1)
    reason_id: NonEmpty | None


class AttackPathView(StrictModel):
    incident_id: NonEmpty
    nodes: list[AttackPathNode]
    edges: list[AttackPathEdge]


class EvidenceView(StrictModel):
    event_id: NonEmpty
    source_type: Literal["nginx", "suricata", "auditd"]
    raw_ref: dict[str, Any]
    redacted_raw_event: Any
    redacted: bool
