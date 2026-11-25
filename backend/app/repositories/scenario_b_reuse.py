"""Internal opt-in reuse; compare stored values, never update them.

Caller must use the same PostgreSQL transaction for reuse and all new rows.
Existing row locks protect content; Detection membership rows are locked
separately. A concurrent insertion of a previously absent ID may conflict;
the caller rolls back, without automatic retry.
"""
import json

from sqlalchemy import select

from app.repositories.postgres import events_table, detections_table, detection_events_table


def _json(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False)


def _same_row(stored, expected, json_fields):
    if set(stored) != set(expected):
        return False
    for field, value in expected.items():
        actual = stored[field]
        if field in json_fields:
            # Canonical JSON avoids Python's True == 1 equality. Conservative:
            # JSONB numeric representation changes may cause rejection.
            if _json(actual) != _json(value):
                return False
        elif actual != value:
            return False
    return True


def reuse_or_insert_event(connection, repository, event) -> int:
    values = repository._prepare_event(event)
    row = connection.execute(select(events_table).where(
        events_table.c.event_id == values["event_id"]).with_for_update()).mappings().first()
    if row is None:
        repository._save_on_connection(connection, event)
        return 0
    if not _same_row(row, values, {"http", "source_fields", "raw_ref", "raw_event"}):
        raise ValueError("existing Event differs from reviewed input")
    return 1


def reuse_or_insert_detection(connection, repository, detection) -> int:
    values, event_ids = repository._prepare_detection(detection)
    row = connection.execute(select(detections_table).where(
        detections_table.c.detection_id == values["detection_id"]).with_for_update()).mappings().first()
    if row is None:
        repository._save_on_connection(connection, detection)
        return 0
    if not _same_row(row, values, {"matched_fields"}):
        raise ValueError("existing Detection differs from replay")
    actual_ids = connection.execute(select(detection_events_table.c.event_id).where(
        detection_events_table.c.detection_id == values["detection_id"]
    ).order_by(detection_events_table.c.event_id).with_for_update()).scalars().all()
    if list(actual_ids) != sorted(event_ids):
        raise ValueError("existing Detection membership differs from replay")
    return 1
