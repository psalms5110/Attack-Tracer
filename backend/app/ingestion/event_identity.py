
"""Deterministic Event ID generation for ingestion."""

import hashlib
import json


class EventIdentityError(ValueError):
    """Raised when the source identity is invalid."""


def generate_event_id(source_id: str, record_locator: str) -> str:
    """Generate a stable Event ID from a source and its record locator.

    The same pair of inputs produces the same ID.
    The locator must remain stable across retries and re-ingestion.
    """
    if not isinstance(source_id, str) or not source_id.strip():
        raise EventIdentityError("source_id must be a non-empty string")

    if not isinstance(record_locator, str) or not record_locator.strip():
        raise EventIdentityError(
            "record_locator must be a non-empty string"
        )

    identity = json.dumps(
        [source_id, record_locator],
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")

    digest = hashlib.sha256(identity).hexdigest()
    return f"evt_{digest}"
