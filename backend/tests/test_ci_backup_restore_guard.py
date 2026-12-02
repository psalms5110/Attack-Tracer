"""Schema comparison diagnostics must not weaken equality."""
from contextlib import redirect_stdout
import io
import unittest
from verify_ci_backup_restore import _require_equal_schema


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
