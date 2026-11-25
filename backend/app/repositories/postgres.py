"""PostgreSQL implementation of EventRepository."""

import json
from datetime import datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    Text,
    asc,
    create_engine,
    desc,
    func,
    insert,
    select,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import Connection, Engine

from app.normalizers.sanitization import sanitize_raw_event
from app.repositories.event_repository import EventFilters, EventRecord


metadata = MetaData()

events_table = Table(
    "events",
    metadata,
    Column("event_id", String, primary_key=True),
    Column("schema_version", String, nullable=False),
    Column("timestamp", DateTime(timezone=True), nullable=False),
    Column("source_type", String, nullable=False),
    Column("event_category", String, nullable=False),
    Column("event_action", String, nullable=False),
    Column("host", String, nullable=True),
    Column("user", String, nullable=True),
    Column("process", String, nullable=True),
    Column("src_ip", String, nullable=True),
    Column("src_port", Integer, nullable=True),
    Column("dst_ip", String, nullable=True),
    Column("dst_port", Integer, nullable=True),
    Column("http", JSONB(none_as_null=True), nullable=True),
    Column("source_fields", JSONB, nullable=False),
    Column("raw_ref", JSONB, nullable=False),
    Column("raw_event", JSONB(none_as_null=True), nullable=True),
)


# ---------------------------------------------------------------------
# Detection tables
# ---------------------------------------------------------------------

detections_table = Table(
    "detections",
    metadata,
    Column("detection_id", String, primary_key=True),
    Column("schema_version", String, nullable=False),
    Column("rule_id", String, nullable=False),
    Column("rule_version", String, nullable=False),
    Column("detected_at", DateTime(timezone=True), nullable=False),
    Column("detection_type", String, nullable=False),
    Column("severity", String, nullable=False),
    Column("confidence", Numeric, nullable=True),
    Column("reason", Text, nullable=False),
    Column("matched_fields", JSONB, nullable=False),
    Column("assessment", String, nullable=False),
    CheckConstraint(
        "schema_version = '0.1.0'",
        name="ck_detections_schema_version",
    ),
    CheckConstraint(
        "severity IN "
        "('informational', 'low', 'medium', 'high', 'critical')",
        name="ck_detections_severity",
    ),
    CheckConstraint(
        "confidence IS NULL OR "
        "(confidence >= 0 AND confidence <= 1)",
        name="ck_detections_confidence",
    ),
    CheckConstraint(
        "assessment IN "
        "('suspicious_activity', 'attack_attempt', 'confirmed_activity')",
        name="ck_detections_assessment",
    ),
)

Index("ix_detections_detected_at", detections_table.c.detected_at)
Index("ix_detections_rule_id", detections_table.c.rule_id)
Index("ix_detections_severity", detections_table.c.severity)


detection_events_table = Table(
    "detection_events",
    metadata,
    Column(
        "detection_id",
        String,
        ForeignKey("detections.detection_id"),
        primary_key=True,
    ),
    Column(
        "event_id",
        String,
        ForeignKey("events.event_id"),
        primary_key=True,
    ),
)


# ---------------------------------------------------------------------
# Incident tables
# ---------------------------------------------------------------------

incidents_table = Table(
    "incidents",
    metadata,
    Column("incident_id", String, primary_key=True),
    Column("schema_version", String, nullable=False),
    Column("title", Text, nullable=False),
    Column("status", String, nullable=False),
    Column("start_time", DateTime(timezone=True), nullable=False),
    Column("end_time", DateTime(timezone=True), nullable=False),
    Column("severity", String, nullable=True),
    Column("confidence", Numeric, nullable=True),
    CheckConstraint(
        "schema_version = '0.1.0'",
        name="ck_incidents_schema_version",
    ),
    CheckConstraint(
        "status IN ('candidate', 'under_review', 'closed')",
        name="ck_incidents_status",
    ),
    CheckConstraint(
        "severity IS NULL OR severity IN "
        "('informational', 'low', 'medium', 'high', 'critical')",
        name="ck_incidents_severity",
    ),
    CheckConstraint(
        "confidence IS NULL OR "
        "(confidence >= 0 AND confidence <= 1)",
        name="ck_incidents_confidence",
    ),
    CheckConstraint(
        "start_time <= end_time",
        name="ck_incidents_time_range",
    ),
)

Index("ix_incidents_start_time", incidents_table.c.start_time)
Index("ix_incidents_status", incidents_table.c.status)


incident_events_table = Table(
    "incident_events",
    metadata,
    Column(
        "incident_id",
        String,
        ForeignKey("incidents.incident_id"),
        primary_key=True,
    ),
    Column(
        "event_id",
        String,
        ForeignKey("events.event_id"),
        primary_key=True,
    ),
)


incident_detections_table = Table(
    "incident_detections",
    metadata,
    Column(
        "incident_id",
        String,
        ForeignKey("incidents.incident_id"),
        primary_key=True,
    ),
    Column(
        "detection_id",
        String,
        ForeignKey("detections.detection_id"),
        primary_key=True,
    ),
)


# ---------------------------------------------------------------------
# Correlation reason tables
# ---------------------------------------------------------------------

correlation_reasons_table = Table(
    "correlation_reasons",
    metadata,
    Column("reason_id", String, primary_key=True),
    Column(
        "incident_id",
        String,
        ForeignKey("incidents.incident_id"),
        nullable=False,
    ),
    Column("description", Text, nullable=False),
)


correlation_reason_events_table = Table(
    "correlation_reason_events",
    metadata,
    Column(
        "reason_id",
        String,
        ForeignKey("correlation_reasons.reason_id"),
        primary_key=True,
    ),
    Column(
        "event_id",
        String,
        ForeignKey("events.event_id"),
        primary_key=True,
    ),
)


# ---------------------------------------------------------------------
# Attack path storage
# ---------------------------------------------------------------------

incident_attack_paths_table = Table(
    "incident_attack_paths",
    metadata,
    Column(
        "incident_id",
        String,
        ForeignKey("incidents.incident_id"),
        primary_key=True,
    ),
    Column("nodes", JSONB, nullable=False),
    Column("edges", JSONB, nullable=False),
)


# Incident-scoped provenance for the full Scenario B storage projection.
# This table is private; never project the binding through existing HTTP APIs.
scenario_b_reason_bindings_table = Table(
    "scenario_b_reason_bindings",
    metadata,
    Column("incident_id", String, ForeignKey("incident_attack_paths.incident_id"), primary_key=True),
    Column("policy", String, nullable=False),
    Column("binding_sha256", String(64), nullable=False),
    Column("binding", JSONB, nullable=False),
    CheckConstraint(
        "policy = 'scenario_b_incident_scoped_reason_v0.1.0'",
        name="ck_scenario_b_binding_policy",
    ),
    CheckConstraint("binding_sha256 ~ '^[a-f0-9]{64}
    """Store and query Common Event records in PostgreSQL."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def create_tables(self) -> None:
        """Create all registered database tables if they do not exist."""
        metadata.create_all(self.engine)

    def save(self, event: EventRecord) -> None:
        """Save one Event using the existing public transaction boundary."""
        values = self._prepare_event(event)
        with self.engine.begin() as connection:
            connection.execute(insert(events_table).values(**values))

    def _save_on_connection(self, connection: Connection, event: EventRecord) -> None:
        connection.execute(insert(events_table).values(**self._prepare_event(event)))

    @staticmethod
    def _prepare_event(event: EventRecord) -> dict:
        event_id = event.get("event_id")

        if not isinstance(event_id, str) or not event_id.strip():
            raise ValueError("event must have a non-empty event_id")

        timestamp = event.get("timestamp")
        if not isinstance(timestamp, str):
            raise ValueError("event timestamp must be a string")

        try:
            parsed_timestamp = datetime.fromisoformat(
                timestamp.replace("Z", "+00:00")
            )
        except ValueError as exc:
            raise ValueError("event timestamp must be ISO 8601") from exc

        if parsed_timestamp.tzinfo is None:
            raise ValueError("event timestamp must include a timezone")

        values = {
            "event_id": event["event_id"],
            "schema_version": event["schema_version"],
            "timestamp": parsed_timestamp.astimezone(timezone.utc),
            "source_type": event["source_type"],
            "event_category": event["event_category"],
            "event_action": event["event_action"],
            "host": event["host"],
            "user": event["user"],
            "process": event["process"],
            "src_ip": event["src_ip"],
            "src_port": event["src_port"],
            "dst_ip": event["dst_ip"],
            "dst_port": event["dst_port"],
            "http": event["http"],
            "source_fields": event["source_fields"],
            "raw_ref": event["raw_ref"],
            "raw_event": event["raw_event"],
        }

        return values

    def get_by_id(self, event_id: str) -> EventRecord | None:
        statement = (
            select(events_table)
            .where(events_table.c.event_id == event_id)
        )

        with self.engine.connect() as connection:
            row = connection.execute(
                statement
            ).mappings().first()

        if row is None:
            return None

        return self._to_event_record(row)

    def list_events(
        self,
        *,
        filters: EventFilters,
        limit: int,
        offset: int,
    ) -> tuple[list[EventRecord], int]:
        if limit < 1:
            raise ValueError("limit must be at least 1")

        if offset < 0:
            raise ValueError("offset must be non-negative")

        conditions = []

        if filters.source_type is not None:
            conditions.append(
                events_table.c.source_type == filters.source_type
            )

        if filters.src_ip is not None:
            conditions.append(
                events_table.c.src_ip == filters.src_ip
            )

        if filters.host is not None:
            conditions.append(
                events_table.c.host == filters.host
            )

        if filters.timestamp_from is not None:
            conditions.append(
                events_table.c.timestamp >= filters.timestamp_from
            )

        if filters.timestamp_to is not None:
            conditions.append(
                events_table.c.timestamp <= filters.timestamp_to
            )

        with self.engine.connect() as connection:
            total_statement = (
                select(func.count())
                .select_from(events_table)
                .where(*conditions)
            )

            total = connection.execute(
                total_statement
            ).scalar_one()

            page_statement = (
                select(events_table)
                .where(*conditions)
                .order_by(
                    desc(events_table.c.timestamp),
                    asc(events_table.c.event_id),
                )
                .limit(limit)
                .offset(offset)
            )

            rows = connection.execute(
                page_statement
            ).mappings().all()

        return [self._to_event_record(row) for row in rows], total

    def get_evidence_by_event_id(
        self,
        event_id: str,
    ) -> dict[str, object] | None:
        """Return redacted raw evidence for an event."""

        statement = (
            select(
                events_table.c.event_id,
                events_table.c.source_type,
                events_table.c.raw_ref,
                events_table.c.raw_event,
            )
            .where(events_table.c.event_id == event_id)
        )

        with self.engine.connect() as connection:
            row = connection.execute(
                statement
            ).mappings().first()

        if row is None:
            return None

        raw_event = row["raw_event"]
        sanitized_raw_event = sanitize_raw_event(raw_event)

        # JSON 문자열은 직렬화 공백 차이 등이 redacted 판정에
        # 영향을 주지 않도록 파싱한 구조끼리 비교한다.
        if isinstance(raw_event, str):
            try:
                original_comparable = json.loads(raw_event)
                sanitized_comparable = json.loads(sanitized_raw_event)
            except (json.JSONDecodeError, TypeError):
                original_comparable = raw_event
                sanitized_comparable = sanitized_raw_event
        else:
            original_comparable = raw_event
            sanitized_comparable = sanitized_raw_event

        redacted = original_comparable != sanitized_comparable

        return {
            "event_id": row["event_id"],
            "source_type": row["source_type"],
            "raw_ref": row["raw_ref"],
            "redacted_raw_event": sanitized_raw_event,
            "redacted": redacted,
        }

    @staticmethod
    def _to_event_record(row) -> EventRecord:
        event = dict(row)

        timestamp = event["timestamp"].astimezone(timezone.utc)
        event["timestamp"] = (
            timestamp.isoformat().replace("+00:00", "Z")
        )

        return event", name="ck_scenario_b_binding_digest"),
    CheckConstraint("jsonb_typeof(binding) = 'object'", name="ck_scenario_b_binding_object"),
    CheckConstraint(
        "(binding->>'incident_id') IS NOT DISTINCT FROM incident_id "
        "AND (binding->>'policy') IS NOT DISTINCT FROM policy "
        "AND (binding->>'binding_sha256') IS NOT DISTINCT FROM binding_sha256",
        name="ck_scenario_b_binding_identity",
    ),
)


class PostgresEventRepository:
    """Store and query Common Event records in PostgreSQL."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def create_tables(self) -> None:
        """Create all registered database tables if they do not exist."""
        metadata.create_all(self.engine)

    def save(self, event: EventRecord) -> None:
        """Save one Event using the existing public transaction boundary."""
        values = self._prepare_event(event)
        with self.engine.begin() as connection:
            connection.execute(insert(events_table).values(**values))

    def _save_on_connection(self, connection: Connection, event: EventRecord) -> None:
        connection.execute(insert(events_table).values(**self._prepare_event(event)))

    @staticmethod
    def _prepare_event(event: EventRecord) -> dict:
        event_id = event.get("event_id")

        if not isinstance(event_id, str) or not event_id.strip():
            raise ValueError("event must have a non-empty event_id")

        timestamp = event.get("timestamp")
        if not isinstance(timestamp, str):
            raise ValueError("event timestamp must be a string")

        try:
            parsed_timestamp = datetime.fromisoformat(
                timestamp.replace("Z", "+00:00")
            )
        except ValueError as exc:
            raise ValueError("event timestamp must be ISO 8601") from exc

        if parsed_timestamp.tzinfo is None:
            raise ValueError("event timestamp must include a timezone")

        values = {
            "event_id": event["event_id"],
            "schema_version": event["schema_version"],
            "timestamp": parsed_timestamp.astimezone(timezone.utc),
            "source_type": event["source_type"],
            "event_category": event["event_category"],
            "event_action": event["event_action"],
            "host": event["host"],
            "user": event["user"],
            "process": event["process"],
            "src_ip": event["src_ip"],
            "src_port": event["src_port"],
            "dst_ip": event["dst_ip"],
            "dst_port": event["dst_port"],
            "http": event["http"],
            "source_fields": event["source_fields"],
            "raw_ref": event["raw_ref"],
            "raw_event": event["raw_event"],
        }

        return values

    def get_by_id(self, event_id: str) -> EventRecord | None:
        statement = (
            select(events_table)
            .where(events_table.c.event_id == event_id)
        )

        with self.engine.connect() as connection:
            row = connection.execute(
                statement
            ).mappings().first()

        if row is None:
            return None

        return self._to_event_record(row)

    def list_events(
        self,
        *,
        filters: EventFilters,
        limit: int,
        offset: int,
    ) -> tuple[list[EventRecord], int]:
        if limit < 1:
            raise ValueError("limit must be at least 1")

        if offset < 0:
            raise ValueError("offset must be non-negative")

        conditions = []

        if filters.source_type is not None:
            conditions.append(
                events_table.c.source_type == filters.source_type
            )

        if filters.src_ip is not None:
            conditions.append(
                events_table.c.src_ip == filters.src_ip
            )

        if filters.host is not None:
            conditions.append(
                events_table.c.host == filters.host
            )

        if filters.timestamp_from is not None:
            conditions.append(
                events_table.c.timestamp >= filters.timestamp_from
            )

        if filters.timestamp_to is not None:
            conditions.append(
                events_table.c.timestamp <= filters.timestamp_to
            )

        with self.engine.connect() as connection:
            total_statement = (
                select(func.count())
                .select_from(events_table)
                .where(*conditions)
            )

            total = connection.execute(
                total_statement
            ).scalar_one()

            page_statement = (
                select(events_table)
                .where(*conditions)
                .order_by(
                    desc(events_table.c.timestamp),
                    asc(events_table.c.event_id),
                )
                .limit(limit)
                .offset(offset)
            )

            rows = connection.execute(
                page_statement
            ).mappings().all()

        return [self._to_event_record(row) for row in rows], total

    def get_evidence_by_event_id(
        self,
        event_id: str,
    ) -> dict[str, object] | None:
        """Return redacted raw evidence for an event."""

        statement = (
            select(
                events_table.c.event_id,
                events_table.c.source_type,
                events_table.c.raw_ref,
                events_table.c.raw_event,
            )
            .where(events_table.c.event_id == event_id)
        )

        with self.engine.connect() as connection:
            row = connection.execute(
                statement
            ).mappings().first()

        if row is None:
            return None

        raw_event = row["raw_event"]
        sanitized_raw_event = sanitize_raw_event(raw_event)

        # JSON 문자열은 직렬화 공백 차이 등이 redacted 판정에
        # 영향을 주지 않도록 파싱한 구조끼리 비교한다.
        if isinstance(raw_event, str):
            try:
                original_comparable = json.loads(raw_event)
                sanitized_comparable = json.loads(sanitized_raw_event)
            except (json.JSONDecodeError, TypeError):
                original_comparable = raw_event
                sanitized_comparable = sanitized_raw_event
        else:
            original_comparable = raw_event
            sanitized_comparable = sanitized_raw_event

        redacted = original_comparable != sanitized_comparable

        return {
            "event_id": row["event_id"],
            "source_type": row["source_type"],
            "raw_ref": row["raw_ref"],
            "redacted_raw_event": sanitized_raw_event,
            "redacted": redacted,
        }

    @staticmethod
    def _to_event_record(row) -> EventRecord:
        event = dict(row)

        timestamp = event["timestamp"].astimezone(timezone.utc)
        event["timestamp"] = (
            timestamp.isoformat().replace("+00:00", "Z")
        )

        return event