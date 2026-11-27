"""Frozen #157 per-reason Incident detail, for comparison only."""
from datetime import timezone
from sqlalchemy import select
from app.repositories.postgres import (incidents_table, incident_events_table,
    incident_detections_table, correlation_reasons_table, correlation_reason_events_table)


class LegacyIncidentDetail:
    def __init__(self, engine):
        self.engine = engine

    def get_by_id(
        self,
        incident_id: str,
    ) -> dict[str, object] | None:
        """Return an Incident with its linked records."""
        statement = select(incidents_table).where(
            incidents_table.c.incident_id == incident_id
        )

        with self.engine.connect() as connection:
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

            reasons = []

            for reason_row in reason_rows:
                reason_event_ids = connection.execute(
                    select(correlation_reason_events_table.c.event_id)
                    .where(
                        correlation_reason_events_table.c.reason_id
                        == reason_row["reason_id"]
                    )
                    .order_by(correlation_reason_events_table.c.event_id)
                ).scalars().all()

                reasons.append(
                    {
                        "reason_id": reason_row["reason_id"],
                        "description": reason_row["description"],
                        "event_ids": list(reason_event_ids),
                    }
                )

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
