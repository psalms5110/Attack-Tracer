
"""Repository for Incident Attack Path storage."""

from sqlalchemy import insert, select
from sqlalchemy.engine import Engine

from app.repositories.postgres import (
    incident_attack_paths_table,
    incident_events_table,
    incidents_table,
    correlation_reasons_table,
)


class PostgresAttackPathRepository:
    """Store and query Attack Path nodes and edges."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    @staticmethod
    def _validate(
        nodes: object,
        edges: object,
    ) -> None:
        if not isinstance(nodes, list) or not nodes:
            raise ValueError("nodes must be a non-empty list")

        if not isinstance(edges, list):
            raise ValueError("edges must be a list")

        node_ids = set()

        for node in nodes:
            if not isinstance(node, dict):
                raise ValueError("Each node must be an object")

            if set(node) != {"node_id", "entity_type", "label"}:
                raise ValueError("Invalid Attack Path node fields")

            for field in ("node_id", "entity_type", "label"):
                value = node[field]
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"{field} must be a non-empty string")

            if node["node_id"] in node_ids:
                raise ValueError("node_id values must be unique")

            node_ids.add(node["node_id"])

        edge_ids = set()

        for edge in edges:
            if not isinstance(edge, dict):
                raise ValueError("Each edge must be an object")

            expected_fields = {
                "edge_id",
                "from_node",
                "to_node",
                "relation",
                "evidence_kind",
                "event_ids",
                "reason_id",
            }

            if set(edge) != expected_fields:
                raise ValueError("Invalid Attack Path edge fields")

            for field in (
                "edge_id",
                "from_node",
                "to_node",
                "relation",
            ):
                value = edge[field]
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"{field} must be a non-empty string")

            if edge["edge_id"] in edge_ids:
                raise ValueError("edge_id values must be unique")

            edge_ids.add(edge["edge_id"])

            if (
                edge["from_node"] not in node_ids
                or edge["to_node"] not in node_ids
            ):
                raise ValueError("Edge references an unknown node")

            evidence_kind = edge["evidence_kind"]
            if (
                not isinstance(evidence_kind, str)
                or evidence_kind not in {"observed", "inferred"}
            ):
                raise ValueError("Invalid evidence_kind")

            event_ids = edge["event_ids"]
            if (
                not isinstance(event_ids, list)
                or not event_ids
                or any(
                    not isinstance(item, str) or not item.strip()
                    for item in event_ids
                )
            ):
                raise ValueError("edge event_ids must be non-empty")

            if len(event_ids) != len(set(event_ids)):
                raise ValueError("edge event_ids must not contain duplicates")

            reason_id = edge["reason_id"]

            if evidence_kind == "inferred":
                if not isinstance(reason_id, str) or not reason_id.strip():
                    raise ValueError(
                        "Inferred edges must have a reason_id"
                    )
            elif reason_id is not None and (
                not isinstance(reason_id, str) or not reason_id.strip()
            ):
                raise ValueError("reason_id must be a string or null")

    def save(
        self,
        incident_id: str,
        nodes: list[dict[str, object]],
        edges: list[dict[str, object]],
    ) -> None:
        """Save an Attack Path for an existing Incident."""
        if not isinstance(incident_id, str) or not incident_id.strip():
            raise ValueError("incident_id must be a non-empty string")

        self._validate(nodes, edges)

        with self.engine.begin() as connection:
            incident = connection.execute(
                select(incidents_table.c.incident_id).where(
                    incidents_table.c.incident_id == incident_id
                )
            ).first()

            if incident is None:
                raise ValueError("Incident does not exist")

            incident_event_ids = set(
                connection.execute(
                    select(incident_events_table.c.event_id).where(
                        incident_events_table.c.incident_id == incident_id
                    )
                ).scalars().all()
            )

            for edge in edges:
                if not set(edge["event_ids"]).issubset(incident_event_ids):
                    raise ValueError(
                        "Every Attack Path edge event_id must belong "
                        "to this Incident"
                    )

            inferred_reason_ids = {
                edge["reason_id"]
                for edge in edges
                if edge["evidence_kind"] == "inferred"
            }

            if inferred_reason_ids:
                existing_reason_ids = set(
                    connection.execute(
                        select(correlation_reasons_table.c.reason_id).where(
                            correlation_reasons_table.c.incident_id
                            == incident_id,
                            correlation_reasons_table.c.reason_id.in_(
                                inferred_reason_ids
                            ),
                        )
                    ).scalars().all()
                )

                if existing_reason_ids != inferred_reason_ids:
                    raise ValueError(
                        "Every inferred edge must reference a reason "
                        "belonging to this Incident"
                    )

            connection.execute(
                insert(incident_attack_paths_table).values(
                    incident_id=incident_id,
                    nodes=nodes,
                    edges=edges,
                )
            )

    def get_by_incident_id(
        self,
        incident_id: str,
    ) -> dict[str, object] | None:
        """Return the Attack Path for an Incident."""
        statement = select(incident_attack_paths_table).where(
            incident_attack_paths_table.c.incident_id == incident_id
        )

        with self.engine.connect() as connection:
            row = connection.execute(statement).mappings().first()

        if row is None:
            return None

        return {
            "incident_id": row["incident_id"],
            "nodes": row["nodes"],
            "edges": row["edges"],
        }
