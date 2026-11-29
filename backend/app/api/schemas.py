
"""Pydantic response models matching docs/specs v0.1.0."""

from typing import Any, Generic, Literal, TypeVar

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    confloat,
    constr,
    field_validator,
    model_validator,
)


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


NonEmpty = constr(min_length=1)
Confidence = confloat(ge=0, le=1)

UTC_TIMESTAMP_PATTERN = (
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$"
)
UtcTimestamp = constr(pattern=UTC_TIMESTAMP_PATTERN)


def reject_duplicate_ids(value: list[str], field_name: str) -> list[str]:
    if len(value) != len(set(value)):
        raise ValueError(f"{field_name} contains duplicates")
    return value


class ErrorDetail(StrictModel):
    code: NonEmpty
    message: NonEmpty


class ErrorResponse(StrictModel):
    error: ErrorDetail


class HttpSummary(StrictModel):
    method: NonEmpty | None
    url_path: NonEmpty | None
    status_code: int | None = Field(ge=100, le=599)


class EventView(StrictModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "allOf": [
                {
                    "if": {
                        "properties": {
                            "event_action": {"const": "http_request"}
                        },
                        "required": ["event_action"],
                    },
                    "then": {
                        "properties": {
                            "http": {"type": "object"}
                        }
                    },
                }
            ]
        },
    )

    schema_version: Literal["0.1.0"]
    event_id: NonEmpty
    timestamp: UtcTimestamp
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

    @model_validator(mode="after")
    def require_http_for_http_request(self):
        if self.event_action == "http_request" and self.http is None:
            raise ValueError(
                "http must be provided when event_action is http_request"
            )
        return self


class DetectionView(StrictModel):
    schema_version: Literal["0.1.0"]
    detection_id: NonEmpty
    rule_id: NonEmpty
    rule_version: NonEmpty
    detected_at: UtcTimestamp
    detection_type: NonEmpty
    severity: Literal["informational", "low", "medium", "high", "critical"]
    confidence: Confidence | None
    reason: NonEmpty
    event_ids: list[NonEmpty] = Field(
        min_length=1,
        json_schema_extra={"uniqueItems": True},
    )
    matched_fields: dict[str, Any]
    assessment: Literal[
        "suspicious_activity", "attack_attempt", "confirmed_activity"
    ]

    @field_validator("event_ids")
    @classmethod
    def validate_event_ids(cls, value):
        return reject_duplicate_ids(value, "event_ids")


class CorrelationReason(StrictModel):
    reason_id: NonEmpty
    description: NonEmpty
    event_ids: list[NonEmpty] = Field(
        min_length=1,
        json_schema_extra={"uniqueItems": True},
    )

    @field_validator("event_ids")
    @classmethod
    def validate_event_ids(cls, value):
        return reject_duplicate_ids(value, "event_ids")


class IncidentView(StrictModel):
    schema_version: Literal["0.1.0"]
    incident_id: NonEmpty
    title: NonEmpty
    status: Literal["candidate", "under_review", "closed"]
    start_time: UtcTimestamp
    end_time: UtcTimestamp
    severity: Literal[
        "informational", "low", "medium", "high", "critical"
    ] | None
    confidence: Confidence | None
    event_ids: list[NonEmpty] = Field(
        min_length=1,
        json_schema_extra={"uniqueItems": True},
    )
    detection_ids: list[NonEmpty] = Field(
        json_schema_extra={"uniqueItems": True}
    )
    correlation_reasons: list[CorrelationReason]

    @field_validator("event_ids")
    @classmethod
    def validate_event_ids(cls, value):
        return reject_duplicate_ids(value, "event_ids")

    @field_validator("detection_ids")
    @classmethod
    def validate_detection_ids(cls, value):
        return reject_duplicate_ids(value, "detection_ids")


T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int = Field(ge=0)
    limit: int = Field(ge=1, le=100)
    offset: int = Field(ge=0)


class TimelineItem(StrictModel):
    event_id: NonEmpty
    observed_at: UtcTimestamp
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


class EvidenceMetadataView(StrictModel):
    """Non-content summary safe for unprivileged local preview screens."""

    event_id: NonEmpty
    source_type: Literal["nginx", "suricata", "auditd"]
    has_raw_reference: bool
    has_redacted_record: bool
    redacted: bool


class DetectionRuleCount(StrictModel):
    rule_id: Literal["DET-001", "DET-002", "DET-003", "DET-004", "other"]
    count: int = Field(ge=0, strict=True)


class DetectionSeverityCount(StrictModel):
    severity: Literal["informational", "low", "medium", "high", "critical", "unknown"]
    count: int = Field(ge=0, strict=True)


class DetectionStatistics(StrictModel):
    total: int = Field(ge=0, strict=True)
    by_rule: list[DetectionRuleCount]
    by_severity: list[DetectionSeverityCount]

    @model_validator(mode="after")
    def validate_distribution(self):
        if [item.rule_id for item in self.by_rule] != [
            "DET-001", "DET-002", "DET-003", "DET-004", "other",
        ]:
            raise ValueError("Invalid Rule distribution")
        if [item.severity for item in self.by_severity] != [
            "informational", "low", "medium", "high", "critical", "unknown",
        ]:
            raise ValueError("Invalid Severity distribution")
        if (sum(item.count for item in self.by_rule) != self.total
                or sum(item.count for item in self.by_severity) != self.total):
            raise ValueError("Detection statistics do not match total")
        return self


class DetectionDisplay(StrictModel):
    detection_id: NonEmpty
    basis_code: Literal["recon", "web", "host", "outbound"] | None
    unique_dst_port_count: int | None = Field(ge=2, le=65536, strict=True)
    observed_span_seconds: float | None = Field(ge=0, le=600)
    time_window_seconds: float | None = Field(gt=0, le=600)

    @model_validator(mode="after")
    def validate_metrics(self):
        metrics = (self.unique_dst_port_count, self.observed_span_seconds, self.time_window_seconds)
        if self.basis_code == "recon":
            if any(value is None for value in metrics) or self.observed_span_seconds > self.time_window_seconds:
                raise ValueError("Invalid recon display metrics")
        elif any(value is not None for value in metrics):
            raise ValueError("Unexpected display metrics")
        return self


class ReasonDisplay(StrictModel):
    reason_id: NonEmpty
    reason_code: Literal["http_pair", "recon_web", "web_host", "host_outbound", "host_outbound_flow_start"] | None


class IncidentDisplay(StrictModel):
    incident_id: NonEmpty
    title_code: Literal["http_pair", "recon_web", "full_scenario"] | None
    reasons: list[ReasonDisplay]

    @model_validator(mode="after")
    def validate_reasons(self):
        reject_duplicate_ids([reason.reason_id for reason in self.reasons], "reason_id")
        return self


class EventDisplay(StrictModel):
    event_id: NonEmpty
    timestamp: UtcTimestamp
    source_type: Literal["nginx", "suricata", "auditd"]
    event_category: Literal["web", "network", "host", "authentication"]
    action_code: Literal["http_request", "access_log", "flow", "dns", "suricata_alert", "process_exec"] | None
    http_method: Literal["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "CONNECT", "TRACE"] | None
    http_status: int | None = Field(ge=100, le=599, strict=True)

    @model_validator(mode="after")
    def validate_http_display(self):
        if self.action_code != "http_request" and (self.http_method is not None or self.http_status is not None):
            raise ValueError("Unexpected HTTP display fields")
        return self
