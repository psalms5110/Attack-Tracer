"""Private incident-scoped binding storage. No HTTP projection."""
from copy import deepcopy

from sqlalchemy import insert, select
from sqlalchemy.engine import Connection, Engine

from app.repositories.postgres import scenario_b_reason_bindings_table

POLICY = "scenario_b_incident_scoped_reason_v0.1.0"


class PostgresScenarioBProvenanceRepository:
    def __init__(self, engine: Engine):
        self.engine = engine

    @staticmethod
    def _insert_on_connection(connection: Connection, binding: dict) -> None:
        """Internal insert only; caller must independently replay before calling."""
        if not isinstance(binding, dict) or set(binding) != {
            "policy", "incident_id", "reason_bindings", "canonical_recon_provenance",
            "canonical_stage_records", "binding_sha256",
        } or binding["policy"] != POLICY:
            raise ValueError("invalid Scenario B binding")
        connection.execute(insert(scenario_b_reason_bindings_table).values(
            incident_id=binding["incident_id"], policy=binding["policy"],
            binding_sha256=binding["binding_sha256"], binding=binding,
        ))

    def get_by_incident_id(self, incident_id: str) -> dict | None:
        """Return a private binding, not an authenticated provenance record."""
        with self.engine.connect() as connection:
            row = connection.execute(select(scenario_b_reason_bindings_table).where(
                scenario_b_reason_bindings_table.c.incident_id == incident_id
            )).mappings().first()
        if row is None:
            return None
        binding = row["binding"]
        if (not isinstance(binding, dict) or binding.get("incident_id") != row["incident_id"]
                or binding.get("policy") != row["policy"]
                or binding.get("binding_sha256") != row["binding_sha256"]):
            raise ValueError("stored binding columns disagree")
        return deepcopy(binding)
