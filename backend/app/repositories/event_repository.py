
"""Database-independent interface for storing normalized events.

This module defines the repository contract only.
It does not select a database or implement persistence.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


EventRecord = dict[str, object]


@dataclass(frozen=True)
class EventFilters:
    """Supported filters for querying normalized events."""

    source_type: str | None = None
    timestamp_from: datetime | None = None
    timestamp_to: datetime | None = None
    src_ip: str | None = None
    host: str | None = None


class EventRepository(Protocol):
    """Interface for persisting and querying Common Event records."""

    def save(self, event: EventRecord) -> None:
        """Persist one normalized event.

        Duplicate event_id behavior must follow the team-approved policy.
        """
        ...

    def get_by_id(self, event_id: str) -> EventRecord | None:
        """Return an event by its exact ID, or None if it does not exist."""
        ...

    def get_timeline_events(self, event_ids: list[str]) -> dict[str, EventRecord]:
        """Return available Timeline projections keyed by exact Event ID.

        Missing references are absent; only event_id, timestamp,
        event_action and event_category are required in each projection.
        """
        ...

    def list_events(
        self,
        *,
        filters: EventFilters,
        limit: int,
        offset: int,
    ) -> tuple[list[EventRecord], int]:
        """Return a page of events and the total number matching filters.

        Results must follow the API contract's deterministic ordering:
        timestamp DESC, event_id ASC.
        """
        ...
