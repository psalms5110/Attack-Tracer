
"""Tests for Attack Path validation."""

import unittest

from app.repositories.attack_path_repository import (
    PostgresAttackPathRepository,
)


def make_nodes() -> list[dict[str, object]]:
    return [
        {
            "node_id": "node-001",
            "entity_type": "ip",
            "label": "192.0.2.10",
        },
        {
            "node_id": "node-002",
            "entity_type": "host",
            "label": "web-server",
        },
    ]


def make_edges() -> list[dict[str, object]]:
    return [
        {
            "edge_id": "edge-001",
            "from_node": "node-001",
            "to_node": "node-002",
            "relation": "connected_to",
            "evidence_kind": "observed",
            "event_ids": ["evt-001"],
            "reason_id": None,
        }
    ]


class TestAttackPathValidation(unittest.TestCase):

    def test_accepts_valid_observed_edge(self):
        PostgresAttackPathRepository._validate(
            make_nodes(),
            make_edges(),
        )

    def test_accepts_valid_inferred_edge(self):
        edges = make_edges()
        edges[0]["evidence_kind"] = "inferred"
        edges[0]["reason_id"] = "reason-001"

        PostgresAttackPathRepository._validate(
            make_nodes(),
            edges,
        )

    def test_rejects_empty_nodes(self):
        with self.assertRaisesRegex(ValueError, "nodes"):
            PostgresAttackPathRepository._validate([], make_edges())

    def test_rejects_duplicate_node_ids(self):
        nodes = make_nodes()
        nodes.append(dict(nodes[0]))

        with self.assertRaisesRegex(ValueError, "node_id"):
            PostgresAttackPathRepository._validate(nodes, make_edges())

    def test_rejects_edge_with_unknown_node(self):
        edges = make_edges()
        edges[0]["to_node"] = "unknown-node"

        with self.assertRaisesRegex(ValueError, "unknown node"):
            PostgresAttackPathRepository._validate(
                make_nodes(),
                edges,
            )

    def test_rejects_invalid_evidence_kind(self):
        edges = make_edges()
        edges[0]["evidence_kind"] = "guessed"

        with self.assertRaisesRegex(ValueError, "evidence_kind"):
            PostgresAttackPathRepository._validate(
                make_nodes(),
                edges,
            )

    def test_rejects_inferred_edge_without_reason(self):
        edges = make_edges()
        edges[0]["evidence_kind"] = "inferred"

        with self.assertRaisesRegex(ValueError, "reason_id"):
            PostgresAttackPathRepository._validate(
                make_nodes(),
                edges,
            )

    def test_rejects_empty_edge_event_ids(self):
        edges = make_edges()
        edges[0]["event_ids"] = []

        with self.assertRaisesRegex(ValueError, "event_ids"):
            PostgresAttackPathRepository._validate(
                make_nodes(),
                edges,
            )

    def test_rejects_duplicate_edge_ids(self):
        edges = make_edges()
        edges.append(dict(edges[0]))

        with self.assertRaisesRegex(ValueError, "edge_id"):
            PostgresAttackPathRepository._validate(
                make_nodes(),
                edges,
            )


if __name__ == "__main__":
    unittest.main()
