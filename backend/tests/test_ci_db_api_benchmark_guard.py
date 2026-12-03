"""Regression for benchmark-only response guards; no database access."""
import unittest

from app.api.schemas import EvidenceMetadataView
from benchmark_response_guard import check_public_response, PRIVATE_KEYS


class BenchmarkResponseGuardTests(unittest.TestCase):
    def test_contract_metadata_booleans_are_not_raw_fields(self):
        body = EvidenceMetadataView(event_id="evt_synthetic", source_type="suricata",
                                    has_raw_reference=True, has_redacted_record=False,
                                    redacted=True).model_dump()
        check_public_response(body, metadata=True)
        check_public_response({"items": [{"event_id": "evt_synthetic"}]})

    def test_private_keys_at_every_depth_still_rejected(self):
        for key in PRIVATE_KEYS:
            with self.subTest(key=key), self.assertRaises(RuntimeError):
                check_public_response({"items":[{"nested":{key:None}}]})

    def test_private_strings_and_witness_markers_still_rejected(self):
        for marker in ("raw_ref", "record_locator", "socket_cookie",
                       "PRIVATE-TEST", "synthetic-ref-test", "tuple-ref-test"):
            with self.subTest(marker=marker), self.assertRaises(RuntimeError):
                check_public_response({"items":[{"description":"contains "+marker}]})

    def test_metadata_does_not_allow_extra_content_or_nonboolean_flags(self):
        body = dict(event_id="evt_synthetic",source_type="nginx",
                    has_raw_reference=True,has_redacted_record=False,redacted=True)
        for modified in (
                dict(body,raw_ref={"source_id":"fixture"}),
                dict(body,has_raw_reference={"source_id":"fixture"}),
                dict(body,has_redacted_record=1),
                dict(body,redacted=None),
                dict(body,extra="fixture"),
        ):
            with self.subTest(keys=tuple(modified)), self.assertRaises(RuntimeError):
                check_public_response(modified,metadata=True)


if __name__ == "__main__":
    unittest.main()
