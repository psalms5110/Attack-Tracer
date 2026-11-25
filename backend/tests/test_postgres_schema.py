
"""Tests for PostgreSQL table definitions."""

import unittest

from app.repositories.postgres import (
    metadata,
    events_table,
    detections_table,
    detection_events_table,
    incidents_table,
    incident_events_table,
    incident_detections_table,
    correlation_reasons_table,
    correlation_reason_events_table,
    incident_attack_paths_table,
    scenario_b_reason_bindings_table,
)


class TestPostgresSchema(unittest.TestCase):

    def test_all_expected_tables_are_registered(self):
        expected_tables = {
            "events",
            "detections",
            "detection_events",
            "incidents",
            "incident_events",
            "incident_detections",
            "correlation_reasons",
            "correlation_reason_events",
            "incident_attack_paths",
            "scenario_b_reason_bindings",
        }

        self.assertEqual(set(metadata.tables.keys()), expected_tables)

    def test_detection_columns(self):
        expected_columns = {
            "detection_id",
            "schema_version",
            "rule_id",
            "rule_version",
            "detected_at",
            "detection_type",
            "severity",
            "confidence",
            "reason",
            "matched_fields",
            "assessment",
        }

        self.assertEqual(
            set(detections_table.c.keys()),
            expected_columns,
        )

    def test_incident_columns(self):
        expected_columns = {
            "incident_id",
            "schema_version",
            "title",
            "status",
            "start_time",
            "end_time",
            "severity",
            "confidence",
        }

        self.assertEqual(
            set(incidents_table.c.keys()),
            expected_columns,
        )

    def test_relationship_tables_have_composite_primary_keys(self):
        tables_and_keys = [
            (detection_events_table, {"detection_id", "event_id"}),
            (incident_events_table, {"incident_id", "event_id"}),
            (incident_detections_table, {"incident_id", "detection_id"}),
            (correlation_reason_events_table, {"reason_id", "event_id"}),
        ]

        for table, expected_keys in tables_and_keys:
            with self.subTest(table=table.name):
                actual_keys = {
                    column.name
                    for column in table.primary_key.columns
                }
                self.assertEqual(actual_keys, expected_keys)

    def test_foreign_key_relationships(self):
        expected_foreign_keys = {
            detection_events_table: {
                "detections.detection_id",
                "events.event_id",
            },
            incident_events_table: {
                "incidents.incident_id",
                "events.event_id",
            },
            incident_detections_table: {
                "incidents.incident_id",
                "detections.detection_id",
            },
            correlation_reasons_table: {
                "incidents.incident_id",
            },
            correlation_reason_events_table: {
                "correlation_reasons.reason_id",
                "events.event_id",
            },
            incident_attack_paths_table: {
                "incidents.incident_id",
            },
            scenario_b_reason_bindings_table: {
                "incident_attack_paths.incident_id",
            },
        }

        for table, expected_targets in expected_foreign_keys.items():
            with self.subTest(table=table.name):
                actual_targets = {
                    foreign_key.target_fullname
                    for foreign_key in table.foreign_keys
                }
                self.assertEqual(actual_targets, expected_targets)

    def test_attack_path_storage_columns(self):
        self.assertEqual(
            set(incident_attack_paths_table.c.keys()),
            {"incident_id", "nodes", "edges"},
        )

    def test_scenario_b_binding_storage_contract(self):
        table = scenario_b_reason_bindings_table
        self.assertEqual(set(table.c.keys()), {"incident_id", "policy", "binding_sha256", "binding"})
        self.assertEqual(set(table.primary_key.columns.keys()), {"incident_id"})
        self.assertTrue(all(not col.nullable for col in table.c))
        self.assertTrue({
            "ck_scenario_b_binding_policy", "ck_scenario_b_binding_digest",
            "ck_scenario_b_binding_object", "ck_scenario_b_binding_identity",
        }.issubset({constraint.name for constraint in table.constraints}))

    def test_detection_and_incident_constraints_exist(self):
        detection_constraints = {
            constraint.name
            for constraint in detections_table.constraints
        }
        incident_constraints = {
            constraint.name
            for constraint in incidents_table.constraints
        }

        self.assertTrue(
            {
                "ck_detections_schema_version",
                "ck_detections_severity",
                "ck_detections_confidence",
                "ck_detections_assessment",
            }.issubset(detection_constraints)
        )

        self.assertTrue(
            {
                "ck_incidents_schema_version",
                "ck_incidents_status",
                "ck_incidents_severity",
                "ck_incidents_confidence",
            }.issubset(incident_constraints)
        )

    def test_expected_indexes_exist(self):
        expected_indexes = {
            "ix_detections_detected_at",
            "ix_detections_rule_id",
            "ix_detections_severity",
            "ix_incidents_start_time",
            "ix_incidents_status",
        }

        actual_indexes = {
            index.name
            for table in metadata.tables.values()
            for index in table.indexes
        }

        self.assertTrue(expected_indexes.issubset(actual_indexes))


if __name__ == "__main__":
    unittest.main()
