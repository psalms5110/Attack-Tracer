
"""PostgreSQL repositories for Detection and related result records."""

from datetime import datetime, timezone

from sqlalchemy import asc, desc, func, insert, select
from sqlalchemy.engine import Connection, Engine
from app.repositories.read_snapshot import read_snapshot

from app.repositories.postgres import (
    detections_table,
    detection_events_table,
    incidents_table,
    incident_events_table,
    incident_detections_table,
    correlation_reasons_table,
    correlation_reason_events_table,
)


RULE_IDS = ("DET-001", "DET-002", "DET-003", "DET-004")
SEVERITIES = ("informational", "low", "medium", "high", "critical")
INCIDENT_STATUSES = ("candidate", "under_review", "closed")


def _filter_value(column, value, allowed, *, other=None, null_only=None):
    if value is None:
        return []
    if other is not None and value == other:
        return [column.not_in(allowed)]
    if null_only is not None and value == null_only:
        return [column.is_(None)]
    if value not in allowed:
        raise ValueError("Invalid result filter")
    return [column == value]


def _page_rows(connection, table, timestamp, identity, limit, offset, predicates=()):
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100")
    if type(offset) is not int or offset < 0:
        raise ValueError("offset must be nonnegative")
    total = connection.execute(select(func.count()).select_from(table).where(*predicates)).scalar_one()
    rows = connection.execute(
        select(table).where(*predicates).order_by(desc(timestamp), asc(identity)).limit(limit).offset(offset)
    ).mappings().all()
    return rows, total


def _group_links(connection, parent, child, ids):
    """Sorted, separate relationship query; no Cartesian product joins."""
    groups = {identity: [] for identity in ids}
    if ids:
        for identity, value in connection.execute(
            select(parent, child).where(parent.in_(ids)).order_by(parent, child)
        ):
            groups[identity].append(value)
    return groups


def _reason_links(connection, ids):
    result = {}
    for start in range(0, len(ids), 1000):
        result.update(_group_links(connection, correlation_reason_events_table.c.reason_id,
                                   correlation_reason_events_table.c.event_id,
                                   ids[start:start + 1000]))
    return result


def _result_row(row, timestamps):
    result = dict(row)
    for name in timestamps:
        result[name] = result[name].astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    if result["confidence"] is not None:
        result["confidence"] = float(result["confidence"])
    return result


class PostgresDetectionRepository:
    """Store and query Detection Result records."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    @staticmethod
    def _parse_utc_timestamp(
        value: object,
        field_name: str,
    ) -> datetime:
        if not isinstance(value, str) or not value.endswith("Z"):
            raise ValueError(
                f"{field_name} must be a UTC ISO 8601 timestamp ending in Z"
            )

        try:
            parsed = datetime.fromisoformat(value[:-1] + "+00:00")
        except ValueError as exc:
            raise ValueError(
                f"{field_name} must be a valid ISO 8601 timestamp"
            ) from exc

        if parsed.utcoffset() != timezone.utc.utcoffset(parsed):
            raise ValueError(f"{field_name} must use UTC")

        return parsed.astimezone(timezone.utc)

    @staticmethod
    def _validate_detection(
        detection: dict[str, object],
    ) -> list[str]:
        required_fields = {
            "schema_version",
            "detection_id",
            "rule_id",
            "rule_version",
            "detected_at",
            "detection_type",
            "severity",
            "confidence",
            "reason",
            "event_ids",
            "matched_fields",
            "assessment",
        }

        if set(detection) != required_fields:
            missing = required_fields - set(detection)
            extra = set(detection) - required_fields
            raise ValueError(
                f"Invalid Detection fields. Missing: {missing}; extra: {extra}"
            )

        if detection["schema_version"] != "0.1.0":
            raise ValueError("schema_version must be 0.1.0")

        for field_name in (
            "detection_id",
            "rule_id",
            "rule_version",
            "detection_type",
            "reason",
        ):
            value = detection[field_name]
            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    f"{field_name} must be a non-empty string"
                )

        severity = detection["severity"]
        if (
            not isinstance(severity, str)
            or severity not in {
                "informational",
                "low",
                "medium",
                "high",
                "critical",
            }
        ):
            raise ValueError("Invalid Detection severity")

        assessment = detection["assessment"]
        if (
            not isinstance(assessment, str)
            or assessment not in {
                "suspicious_activity",
                "attack_attempt",
                "confirmed_activity",
            }
        ):
            raise ValueError("Invalid Detection assessment")

        confidence = detection["confidence"]
        if confidence is not None:
            if (
                isinstance(confidence, bool)
                or not isinstance(confidence, (int, float))
                or not 0 <= confidence <= 1
            ):
                raise ValueError(
                    "confidence must be between 0 and 1 or null"
                )

        event_ids = detection["event_ids"]
        if (
            not isinstance(event_ids, list)
            or not event_ids
            or any(
                not isinstance(item, str) or not item.strip()
                for item in event_ids
            )
        ):
            raise ValueError(
                "event_ids must be a non-empty string list"
            )

        if len(event_ids) != len(set(event_ids)):
            raise ValueError("event_ids must not contain duplicates")

        if not isinstance(detection["matched_fields"], dict):
            raise ValueError("matched_fields must be an object")

        return event_ids

    def save(self, detection: dict[str, object]) -> None:
        """Save one Detection and its Event relationships atomically."""
        prepared = self._prepare_detection(detection)
        with self.engine.begin() as connection:
            self._insert_detection(connection, *prepared)

    def _save_on_connection(self, connection: Connection, detection: dict[str, object]) -> None:
        self._insert_detection(connection, *self._prepare_detection(detection))

    def _prepare_detection(self, detection: dict[str, object]):
        event_ids = self._validate_detection(detection)

        detected_at = self._parse_utc_timestamp(
            detection["detected_at"],
            "detected_at",
        )

        values = {
            "detection_id": detection["detection_id"],
            "schema_version": detection["schema_version"],
            "rule_id": detection["rule_id"],
            "rule_version": detection["rule_version"],
            "detected_at": detected_at,
            "detection_type": detection["detection_type"],
            "severity": detection["severity"],
            "confidence": detection["confidence"],
            "reason": detection["reason"],
            "matched_fields": detection["matched_fields"],
            "assessment": detection["assessment"],
        }

        return values, event_ids

    @staticmethod
    def _insert_detection(connection: Connection, values, event_ids) -> None:
        connection.execute(
            insert(detections_table).values(**values)
        )

        connection.execute(
            insert(detection_events_table),
            [
                {
                    "detection_id": values["detection_id"],
                    "event_id": event_id,
                }
                for event_id in event_ids
            ],
        )

    def get_by_id(
        self,
        detection_id: str,
    ) -> dict[str, object] | None:
        """Return a Detection Result with its linked Event IDs."""
        statement = select(detections_table).where(
            detections_table.c.detection_id == detection_id
        )

        with read_snapshot(self.engine) as connection:
            row = connection.execute(
                statement
            ).mappings().first()

            if row is None:
                return None

            event_statement = (
                select(detection_events_table.c.event_id)
                .where(
                    detection_events_table.c.detection_id == detection_id
                )
                .order_by(detection_events_table.c.event_id)
            )

            event_ids = connection.execute(
                event_statement
            ).scalars().all()

        result = dict(row)

        result["detected_at"] = (
            result["detected_at"]
            .astimezone(timezone.utc)
            .isoformat()
            .replace("+00:00", "Z")
        )

        if result["confidence"] is not None:
            result["confidence"] = float(result["confidence"])

        result["event_ids"] = list(event_ids)

        return result


    def list_page(self, *, limit: int, offset: int, rule_id=None, severity=None):
        """Fetch a filtered page and memberships, in at most three executions."""
        predicates = (
            _filter_value(detections_table.c.rule_id, rule_id, RULE_IDS, other="other")
            + _filter_value(detections_table.c.severity, severity, SEVERITIES)
        )
        with read_snapshot(self.engine) as connection:
            rows, total = _page_rows(connection, detections_table,
                                     detections_table.c.detected_at,
                                     detections_table.c.detection_id, limit, offset, predicates)
            ids = [row["detection_id"] for row in rows]
            links = _group_links(connection, detection_events_table.c.detection_id,
                                 detection_events_table.c.event_id, ids)
        items = []
        for row in rows:
            result = _result_row(row, ("detected_at",))
            result["event_ids"] = links[row["detection_id"]]
            items.append(result)
        return items, total


    def statistics(self) -> dict:
        """Count stored Detection records in one statement and one DB snapshot.

        Keep chart labels fixed to the current rule catalog. Other rule IDs
        are counted without returning potentially sensitive arbitrary strings.
        No Event/Incident joins, pagination, or record content is read.
        """
        rules = RULE_IDS
        severities = SEVERITIES
        columns = [
            *(func.count().filter(detections_table.c.rule_id == rule)
              for rule in rules),
            *(func.count().filter(detections_table.c.severity == severity)
              for severity in severities),
        ]
        with self.engine.connect() as connection:
            row = connection.execute(
                select(func.count(), *columns).select_from(detections_table)
            ).one()
        total = row[0]
        rule_counts = list(row[1:1 + len(rules)])
        severity_counts = list(row[1 + len(rules):])
        return {
            "total": total,
            "by_rule": [
                {"rule_id": key, "count": count}
                for key, count in zip(
                    (*rules, "other"),
                    (*rule_counts, total - sum(rule_counts)),
                )
            ],
            "by_severity": [
                {"severity": key, "count": count}
                for key, count in zip(
                    (*severities, "unknown"),
                    (*severity_counts, total - sum(severity_counts)),
                )
            ],
        }


class PostgresIncidentRepository(PostgresDetectionRepository):
    """Store and query Incident records and their relationships."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    @staticmethod
    def _validate_incident(
        incident: dict[str, object],
    ) -> tuple[list[str], list[str], list[dict[str, object]]]:
        required_fields = {
            "schema_version",
            "incident_id",
            "title",
            "status",
            "start_time",
            "end_time",
            "severity",
            "confidence",
            "event_ids",
            "detection_ids",
            "correlation_reasons",
        }

        if set(incident) != required_fields:
            missing = required_fields - set(incident)
            extra = set(incident) - required_fields
            raise ValueError(
                f"Invalid Incident fields. Missing: {missing}; extra: {extra}"
            )

        if incident["schema_version"] != "0.1.0":
            raise ValueError("schema_version must be 0.1.0")

        for field_name in ("incident_id", "title"):
            value = incident[field_name]
            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    f"{field_name} must be a non-empty string"
                )

        status = incident["status"]
        if (
            not isinstance(status, str)
            or status not in {
                "candidate",
                "under_review",
                "closed",
            }
        ):
            raise ValueError("Invalid Incident status")

        severity = incident["severity"]
        if severity is not None and (
            not isinstance(severity, str)
            or severity not in {
                "informational",
                "low",
                "medium",
                "high",
                "critical",
            }
        ):
            raise ValueError("Invalid Incident severity")

        confidence = incident["confidence"]
        if confidence is not None:
            if (
                isinstance(confidence, bool)
                or not isinstance(confidence, (int, float))
                or not 0 <= confidence <= 1
            ):
                raise ValueError(
                    "confidence must be between 0 and 1 or null"
                )

        event_ids = incident["event_ids"]
        detection_ids = incident["detection_ids"]
        reasons = incident["correlation_reasons"]

        if (
            not isinstance(event_ids, list)
            or not event_ids
            or any(
                not isinstance(item, str) or not item.strip()
                for item in event_ids
            )
        ):
            raise ValueError(
                "event_ids must be a non-empty string list"
            )

        if len(event_ids) != len(set(event_ids)):
            raise ValueError("event_ids must not contain duplicates")

        if (
            not isinstance(detection_ids, list)
            or any(
                not isinstance(item, str) or not item.strip()
                for item in detection_ids
            )
        ):
            raise ValueError("detection_ids must be a string list")

        if len(detection_ids) != len(set(detection_ids)):
            raise ValueError("detection_ids must not contain duplicates")

        if not isinstance(reasons, list):
            raise ValueError("correlation_reasons must be a list")

        reason_ids = set()

        for reason in reasons:
            if not isinstance(reason, dict):
                raise ValueError(
                    "Each correlation reason must be an object"
                )

            if set(reason) != {
                "reason_id",
                "description",
                "event_ids",
            }:
                raise ValueError("Invalid correlation reason fields")

            reason_id = reason["reason_id"]
            description = reason["description"]
            reason_event_ids = reason["event_ids"]

            if not isinstance(reason_id, str) or not reason_id.strip():
                raise ValueError("reason_id must be a non-empty string")

            if reason_id in reason_ids:
                raise ValueError("reason_ids must not contain duplicates")

            reason_ids.add(reason_id)

            if (
                not isinstance(description, str)
                or not description.strip()
            ):
                raise ValueError(
                    "description must be a non-empty string"
                )

            if (
                not isinstance(reason_event_ids, list)
                or not reason_event_ids
                or any(
                    not isinstance(item, str) or not item.strip()
                    for item in reason_event_ids
                )
            ):
                raise ValueError(
                    "correlation reason event_ids must be non-empty"
                )

            if len(reason_event_ids) != len(set(reason_event_ids)):
                raise ValueError(
                    "correlation reason event_ids must not contain duplicates"
                )

        return event_ids, detection_ids, reasons

    def save(self, incident: dict[str, object]) -> None:
        """Save an Incident and all relationships atomically."""
        prepared = self._prepare_incident(incident)
        with self.engine.begin() as connection:
            self._insert_incident(connection, *prepared)

    def _save_on_connection(self, connection: Connection, incident: dict[str, object]) -> None:
        self._insert_incident(connection, *self._prepare_incident(incident))

    def _prepare_incident(self, incident: dict[str, object]):
        event_ids, detection_ids, reasons = self._validate_incident(
            incident
        )

        start_time = self._parse_utc_timestamp(
            incident["start_time"],
            "start_time",
        )

        end_time = self._parse_utc_timestamp(
            incident["end_time"],
            "end_time",
        )

        if start_time > end_time:
            raise ValueError(
                "start_time must not be later than end_time"
            )

        values = {
            "incident_id": incident["incident_id"],
            "schema_version": incident["schema_version"],
            "title": incident["title"],
            "status": incident["status"],
            "start_time": start_time,
            "end_time": end_time,
            "severity": incident["severity"],
            "confidence": incident["confidence"],
        }

        return values, event_ids, detection_ids, reasons

    @staticmethod
    def _insert_incident(connection: Connection, values, event_ids, detection_ids, reasons) -> None:
        connection.execute(
            insert(incidents_table).values(**values)
        )

        connection.execute(
            insert(incident_events_table),
            [
                {
                    "incident_id": values["incident_id"],
                    "event_id": event_id,
                }
                for event_id in event_ids
            ],
        )

        if detection_ids:
            connection.execute(
                insert(incident_detections_table),
                [
                    {
                        "incident_id": values["incident_id"],
                        "detection_id": detection_id,
                    }
                    for detection_id in detection_ids
                ],
            )

        for reason in reasons:
            connection.execute(
                insert(correlation_reasons_table).values(
                    reason_id=reason["reason_id"],
                    incident_id=values["incident_id"],
                    description=reason["description"],
                )
            )

            connection.execute(
                insert(correlation_reason_events_table),
                [
                    {
                        "reason_id": reason["reason_id"],
                        "event_id": event_id,
                    }
                    for event_id in reason["event_ids"]
                ],
            )

    def get_by_id(
        self,
        incident_id: str,
    ) -> dict[str, object] | None:
        """Return an Incident with its linked records."""
        statement = select(incidents_table).where(
            incidents_table.c.incident_id == incident_id
        )

        with read_snapshot(self.engine) as connection:
            row = connection.execute(
                statement
            ).mappings().first()

            if row is None:
                return None

            event_ids = connection.execute(
                select(incident_events_table.c.event_id)
                .where(
                    incident_events_table.c.incident_id == incident_id
                )
                .order_by(incident_events_table.c.event_id)
            ).scalars().all()

            detection_ids = connection.execute(
                select(incident_detections_table.c.detection_id)
                .where(
                    incident_detections_table.c.incident_id == incident_id
                )
                .order_by(incident_detections_table.c.detection_id)
            ).scalars().all()

            reason_rows = connection.execute(
                select(
                    correlation_reasons_table.c.reason_id,
                    correlation_reasons_table.c.description,
                )
                .where(
                    correlation_reasons_table.c.incident_id == incident_id
                )
                .order_by(correlation_reasons_table.c.reason_id)
            ).mappings().all()

            reason_events = _reason_links(connection, [r["reason_id"] for r in reason_rows])
            reasons = [
                {"reason_id": r["reason_id"], "description": r["description"],
                 "event_ids": reason_events[r["reason_id"]]}
                for r in reason_rows
            ]

        result = dict(row)

        for field_name in ("start_time", "end_time"):
            result[field_name] = (
                result[field_name]
                .astimezone(timezone.utc)
                .isoformat()
                .replace("+00:00", "Z")
            )

        if result["confidence"] is not None:
            result["confidence"] = float(result["confidence"])

        result["event_ids"] = list(event_ids)
        result["detection_ids"] = list(detection_ids)
        result["correlation_reasons"] = reasons

        return result


    def list_page(self, *, limit: int, offset: int, severity=None, status=None):
        """Fetch page, memberships and reasons with bounded parameter batches.

        Parent page and each child collection remain separate to avoid a
        multiplicative join. All reads use a single repeatable snapshot.
        """
        predicates = (
            _filter_value(incidents_table.c.severity, severity, SEVERITIES, null_only="unknown")
            + _filter_value(incidents_table.c.status, status, INCIDENT_STATUSES)
        )
        with read_snapshot(self.engine) as connection:
            rows, total = _page_rows(connection, incidents_table,
                                     incidents_table.c.start_time,
                                     incidents_table.c.incident_id, limit, offset, predicates)
            ids = [row["incident_id"] for row in rows]
            if not ids:
                return [], total
            events = _group_links(connection, incident_events_table.c.incident_id,
                                  incident_events_table.c.event_id, ids)
            detections = _group_links(connection, incident_detections_table.c.incident_id,
                                      incident_detections_table.c.detection_id, ids)
            reason_rows = connection.execute(
                select(correlation_reasons_table.c.incident_id,
                       correlation_reasons_table.c.reason_id,
                       correlation_reasons_table.c.description)
                .where(correlation_reasons_table.c.incident_id.in_(ids))
                .order_by(correlation_reasons_table.c.incident_id,
                          correlation_reasons_table.c.reason_id)
            ).mappings().all()
            reason_ids = [row["reason_id"] for row in reason_rows]
            # Bounded parent page does not bound children; use chunks for
            # bind-parameter safety. Typical small reason sets use one query.
            reason_events = _reason_links(connection, reason_ids)
        reasons = {identity: [] for identity in ids}
        for reason in reason_rows:
            reasons[reason["incident_id"]].append({
                "reason_id": reason["reason_id"],
                "description": reason["description"],
                "event_ids": reason_events[reason["reason_id"]],
            })
        items = []
        for row in rows:
            identity = row["incident_id"]
            result = _result_row(row, ("start_time", "end_time"))
            result["event_ids"] = events[identity]
            result["detection_ids"] = detections[identity]
            result["correlation_reasons"] = reasons[identity]
            items.append(result)
        return items, total
