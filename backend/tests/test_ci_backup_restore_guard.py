"""Schema comparison diagnostics must not weaken equality."""
from contextlib import redirect_stdout
import io
import unittest
from verify_ci_backup_restore import _require_equal_schema, _CHECK_FORMS, _array_check_forms


class BackupSchemaTests(unittest.TestCase):
    def test_equal(self):
        with redirect_stdout(io.StringIO()) as out:
            _require_equal_schema({"events": {"columns": [("id", "TEXT", False, None)]}},
                                  {"events": {"columns": [("id", "TEXT", False, None)]}})
        self.assertEqual(out.getvalue(), "")

    def test_different(self):
        with redirect_stdout(io.StringIO()) as out, self.assertRaisesRegex(RuntimeError, "Restored schema mismatch"):
            _require_equal_schema({"events": {"columns": [("id", "TEXT", False, None)]}},
                                  {"events": {"columns": [("id", "TEXT", True, None)]}})
        self.assertIn("events.columns", out.getvalue())

    def test_table_set(self):
        with self.assertRaisesRegex(RuntimeError, "table set mismatch"):
            _require_equal_schema({"events": {}}, {"incidents": {}})

    def test_only_observed_equivalent_array_cast_forms(self):
        for (table, name), spec in _CHECK_FORMS.items():
            original, restored = _array_check_forms(*spec)
            with self.subTest(table=table, name=name):
                left = {table: {"checks": [{"name": name, "sqltext": original, "comment": None}]}}
                right = {table: {"checks": [{"name": name, "sqltext": restored, "comment": None}]}}
                _require_equal_schema(left, right)
                self.assertEqual(right[table]["checks"][0]["sqltext"], restored)

    def test_changed_constraint_is_not_equivalent(self):
        table, name = "detections", "ck_detections_severity"
        original, restored = _array_check_forms(*_CHECK_FORMS[(table, name)])
        def schema(expr, constraint=name, comment=None):
            return {table: {"checks": [{"name": constraint, "sqltext": expr, "comment": comment}]}}
        for left, right in (
            (schema(original), schema(restored.replace("'critical'", "'unknown'"))),
            (schema(original), schema(restored.replace(" = ANY", " <> ANY"))),
            (schema(original), schema(restored, comment="changed")),
            (schema(original), schema(restored, constraint="other")),
            (schema(original, constraint="unlisted"), schema(restored, constraint="unlisted")),
        ):
            with self.subTest(right=right), redirect_stdout(io.StringIO()), self.assertRaises(RuntimeError):
                _require_equal_schema(left, right)

    def test_nullable_guard_not_removed(self):
        table, name = "incidents", "ck_incidents_severity"
        original, restored = _array_check_forms(*_CHECK_FORMS[(table, name)])
        left = {table: {"checks": [{"name": name, "sqltext": original}]}}
        right = {table: {"checks": [{"name": name, "sqltext": restored.removeprefix("severity IS NULL OR (").removesuffix(")")} ]}}
        with redirect_stdout(io.StringIO()), self.assertRaises(RuntimeError):
            _require_equal_schema(left, right)
