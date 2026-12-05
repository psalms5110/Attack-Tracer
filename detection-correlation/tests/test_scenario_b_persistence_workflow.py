"""Synthetic persistence orchestration tests; no database network access."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

from detection_engine.scenario_b_persistence_workflow import (
    main, verified_handoff, _database_url, verify_workflow_storage,
)
from detection_engine.scenario_b_workflow import build_run_package
import test_scenario_b_prediction as fixture
from test_scenario_b import BASE

MODULE = "detection_engine.scenario_b_persistence_workflow"


class PersistenceWorkflowTests(unittest.TestCase):
    def setUp(self):
        sample = fixture.PredictionMatchingTests()
        sample.setUp()
        self.events, self.review = sample.events, sample.review
        self.package = build_run_package(self.events, self.review, detected_at=BASE)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.args = []
        for name, value in (("events", self.events), ("review", self.review), ("package", self.package)):
            path = root / (name + ".json")
            path.write_text("".join(json.dumps(e) + "\n" for e in value)
                            if name == "events" else json.dumps(value), encoding="utf-8")
            self.args += ["--" + name, str(path)]
        self.dbargs = ["--database-url-env", "TEST_PG_URL", "--expected-database", "local_test"]
        # Fabricated URL, no actual connection.
        self.url = "postgresql+psycopg://test:" + "fixture" + "@127.0.0.1:5432/local_test"

    def call(self, args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = main(args)
        return rc, out.getvalue(), err.getvalue()

    def test_plan_is_offline_and_aggregate_only(self):
        with patch(MODULE + ".create_engine") as factory:
            rc, out, err = self.call(["plan", *self.args])
            factory.assert_not_called()
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(out)["status"], "ready_for_explicit_insert")
        self.assertFalse(json.loads(out)["database_written"])
        self.assertEqual(err, "")
        self.assertNotIn("inc_", out)
        self.assertNotIn("sha256", out)

    def test_incomplete_or_tampered_package_rejected(self):
        review = dict(self.review, host_outbound_links=[])
        partial = build_run_package(self.events, review, detected_at=BASE)
        with self.assertRaises(ValueError):
            verified_handoff(self.events, review, partial)
        bad = dict(self.package, receipt=dict(self.package["receipt"], events_sha256="0" * 64))
        with self.assertRaises(ValueError):
            verified_handoff(self.events, self.review, bad)

    def test_database_destination_and_explicit_confirmation(self):
        with patch.dict("os.environ", {"TEST_PG_URL": self.url}):
            self.assertEqual(_database_url("TEST_PG_URL", "local_test").host, "127.0.0.1")
            with self.assertRaises(ValueError):
                _database_url("TEST_PG_URL", "other")
        for value in (self.url.replace("127.0.0.1", "example.invalid"), self.url + "?host=other",
                      self.url.replace(":5432", ""), "sqlite:///test"):
            with patch.dict("os.environ", {"TEST_PG_URL": value}):
                with self.assertRaises(ValueError):
                    _database_url("TEST_PG_URL", "local_test")
        with patch(MODULE + ".create_engine") as factory:
            for mode, extra in (("insert", self.dbargs), ("verify", self.dbargs + ["--confirm-insert"]),
                                ("plan", self.dbargs)):
                self.assertEqual(self.call([mode, *self.args, *extra])[0], 2)
            factory.assert_not_called()

    def test_insert_readback_outcome_and_no_automatic_retry(self):
        with patch.dict("os.environ", {"TEST_PG_URL": self.url}), \
                patch(MODULE + ".create_engine") as factory, \
                patch(MODULE + "._check_database"), \
                patch(MODULE + ".insert_workflow_storage") as insert, \
                patch(MODULE + ".verify_workflow_storage") as verify:
            insert.return_value = {"database_written": True}
            args = ["insert", *self.args, *self.dbargs, "--confirm-insert"]
            rc, out, _ = self.call(args)
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(out)["status"], "committed_and_readback_verified")
            verify.side_effect = ValueError("PRIVATE")
            rc, out, err = self.call(args)
            self.assertEqual(rc, 3)
            self.assertEqual(out, "")
            self.assertIn("committed", err)
            self.assertNotIn("PRIVATE", err)
            self.assertEqual(insert.call_count, 2)
            verify.reset_mock()
            insert.side_effect = ValueError("PRIVATE")
            self.assertEqual(self.call(args)[0], 4)
            verify.assert_not_called()
            self.assertEqual(insert.call_count, 3)
            self.assertEqual(factory.return_value.dispose.call_count, 3)

    def test_verify_does_not_insert(self):
        with patch.dict("os.environ", {"TEST_PG_URL": self.url}), \
                patch(MODULE + ".create_engine"), patch(MODULE + "._check_database"), \
                patch(MODULE + ".insert_workflow_storage") as insert, \
                patch(MODULE + ".verify_workflow_storage",
                      return_value={"status": "readback_verified", "database_written": False}):
            rc, out, _ = self.call(["verify", *self.args, *self.dbargs])
            self.assertEqual(rc, 0)
            self.assertFalse(json.loads(out)["database_written"])
            insert.assert_not_called()

    def test_readback_rejects_missing_or_changed_projection(self):
        engine = Mock()
        engine.dialect.name = "postgresql"
        bundle = self.package["report"]["unpersisted_storage_handoff"]
        with patch(MODULE + ".PostgresIncidentRepository") as incident, \
                patch(MODULE + ".PostgresAttackPathRepository") as path, \
                patch(MODULE + ".verify_persisted_scenario_b_binding") as binding:
            args = dict(events=self.events, review=self.review, package=self.package)
            incident.return_value.get_by_id.return_value = bundle["incident"]
            path.return_value.get_by_incident_id.return_value = bundle["attack_path"]
            binding.return_value = True
            self.assertTrue(verify_workflow_storage(engine, **args)["incident_path_binding_verified"])
            path.return_value.get_by_incident_id.return_value = None
            with self.assertRaises(ValueError):
                verify_workflow_storage(engine, **args)


if __name__ == "__main__":
    unittest.main()
