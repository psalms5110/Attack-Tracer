
"""In-memory EventRepository implementation for development and tests."""

from datetime import datetime

from app.repositories.event_repository import EventFilters, EventRecord
from copy import deepcopy

class InMemoryEventRepository:
    """Store events in memory without requiring a database.

    Duplicate-ID handling here is a temporary development choice, not
    an approved production persistence policy.
    """

    def __init__(self) -> None:
        self._events: dict[str, EventRecord] = {}

    def save(self, event: EventRecord) -> None:
        event_id = event.get("event_id")

        if not isinstance(event_id, str) or not event_id.strip():
            raise ValueError("event must have a non-empty event_id")

        if event_id in self._events:
            raise ValueError(f"event_id already exists: {event_id}")

        self._events[event_id] = deepcopy(event)

    def get_by_id(self, event_id: str) -> EventRecord | None:
        event = self._events.get(event_id)
        return deepcopy(event) if event is not None else None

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

        matching = [
            event
            for event in self._events.values()
            if self._matches(event, filters)
        ]

        matching.sort(
            key=lambda event: (
                -self._timestamp(event).timestamp(),
                str(event["event_id"]),
            )
        )

        total = len(matching)
        page = matching[offset : offset + limit]
        return deepcopy(page), total

    @staticmethod
    def _timestamp(event: EventRecord) -> datetime:
        value = event.get("timestamp")
        if not isinstance(value, str):
            raise ValueError("event timestamp must be a string")

        try:
            timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("event timestamp must be ISO 8601") from exc

        if timestamp.tzinfo is None:
            raise ValueError("event timestamp must include a timezone")

        return timestamp

    @classmethod
    def _matches(
        cls,
        event: EventRecord,
        filters: EventFilters,
    ) -> bool:
        if filters.source_type is not None:
            if event.get("source_type") != filters.source_type:
                return False

        if filters.src_ip is not None:
            if event.get("src_ip") != filters.src_ip:
                return False

        if filters.host is not None:
            if event.get("host") != filters.host:
                return False

        timestamp = cls._timestamp(event)

        if filters.timestamp_from is not None:
            if timestamp < filters.timestamp_from:
                return False

        if filters.timestamp_to is not None:
            if timestamp > filters.timestamp_to:
                return False

        return True
