import sys
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ingestion.event_identity import (
    EventIdentityError,
    generate_event_id,
)


class TestEventIdentity(unittest.TestCase):

    def test_same_source_and_locator_produce_same_id(self):
        first = generate_event_id(
            "baseline-001-nginx",
            "line:1",
        )
        second = generate_event_id(
            "baseline-001-nginx",
            "line:1",
        )

        self.assertEqual(first, second)

    def test_different_source_produces_different_id(self):
        first = generate_event_id("source-a", "line:1")
        second = generate_event_id("source-b", "line:1")

        self.assertNotEqual(first, second)

    def test_different_locator_produces_different_id(self):
        first = generate_event_id("source-a", "line:1")
        second = generate_event_id("source-a", "line:2")

        self.assertNotEqual(first, second)

    def test_id_has_expected_format(self):
        event_id = generate_event_id("source-a", "line:1")

        self.assertTrue(event_id.startswith("evt_"))
        self.assertEqual(len(event_id), 68)

    def test_empty_source_id_is_rejected(self):
        with self.assertRaises(EventIdentityError):
            generate_event_id("", "line:1")

    def test_empty_record_locator_is_rejected(self):
        with self.assertRaises(EventIdentityError):
            generate_event_id("source-a", "   ")


if __name__ == "__main__":
    unittest.main()