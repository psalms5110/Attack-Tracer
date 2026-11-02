
"""PostgreSQL implementation of EventRepository."""

from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    DateTime,
    Integer,
    MetaData,
    String,
    Table,
    asc,
    create_engine,
    desc,
    func,
    insert,
    select,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import Engine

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


class PostgresEventRepository:
    """Store and query Common Event records in PostgreSQL."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def create_tables(self) -> None:
        """Create the events table if it does not exist."""
        metadata.create_all(self.engine)

    def save(self, event: EventRecord) -> None:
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

        with self.engine.begin() as connection:
            connection.execute(insert(events_table).values(**values))

    def get_by_id(self, event_id: str) -> EventRecord | None:
        statement = (
            select(events_table)
            .where(events_table.c.event_id == event_id)
        )

        with self.engine.connect() as connection:
            row = connection.execute(statement).mappings().first()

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
            total = connection.execute(total_statement).scalar_one()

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

    @staticmethod
    def _to_event_record(row) -> EventRecord:
        event = dict(row)

        timestamp = event["timestamp"].astimezone(timezone.utc)
        event["timestamp"] = (
            timestamp.isoformat().replace("+00:00", "Z")
        )

        return event
