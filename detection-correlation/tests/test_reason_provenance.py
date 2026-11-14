"""Offline provenance sidecar contract tests using real synthetic Correlation."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tests'))

import test_recon_web_handoff as fixtures
from detection_engine.reason_provenance import (
    build_reason_provenance_record,
    verify_reason_provenance_record,
)

INCIDENT = 'inc_' + 'a' * 64


class ReasonProvenanceTests(unittest.TestCase):
    def setUp(self):
        parent = fixtures.ReconWebHandoffTests()
        parent.setUp()
        self.handoff = parent.project()
        self.reason = copy.deepcopy(self.handoff['backend_reason'])
        self.record = build_reason_provenance_record(INCIDENT, self.handoff)

    def build(self, handoff=None, incident_id=INCIDENT):
        return build_reason_provenance_record(incident_id, self.handoff if handoff is None else handoff)

    def verify(self, record=None, reason=None, incident_id=INCIDENT):
        return verify_reason_provenance_record(
            self.record if record is None else record,
            self.reason if reason is None else reason,
            incident_id=incident_id,
        )

    def test_success_hash_and_reason_binding(self):
        self.assertTrue(self.verify())
        self.assertEqual(self.record['reason_id'], self.reason['reason_id'])
        self.assertEqual(self.record['evidence_kind'], 'inferred')
        self.assertEqual(self.record['relation_type'], 'candidate_recon_precedes_web')
        self.assertEqual(self.record['incident_id'], INCIDENT)
        self.assertEqual(len(self.record['record_sha256']), 64)

    def test_exact_whitelist_record(self):
        self.assertEqual(set(self.record), {
            'schema_version', 'incident_id', 'reason_id', 'reason_version',
            'relation_type', 'evidence_kind', 'event_ids', 'detection_ids',
            'matching_criteria', 'limitations', 'backend_reason_sha256', 'record_sha256',
        })

    def test_repeated_calls_are_deterministic(self):
        self.assertEqual(self.record, self.build())

    def test_record_omits_raw_log_and_network_values(self):
        data = json.dumps(self.record)
        for secret in ('192.0.2.10', '192.0.2.20', 'id=1%27',
                       'private/synthetic', 'raw_event', 'raw_ref', 'src_ip', 'dst_ip'):
            with self.subTest(secret=secret):
                self.assertNotIn(secret, data)

    def test_caller_data_not_mutated(self):
        original = copy.deepcopy(self.handoff)
        result = self.build()
        result['event_ids'].append('new_evt')
        result['limitations'].append('not approved')
        result['matching_criteria']['window_seconds'] = -10
        self.assertEqual(original, self.handoff)

    def test_wrong_incident_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Incident mismatch'):
            self.verify(incident_id='inc_' + 'b'*64)

    def test_illegal_incident_identifier_rejected(self):
        for incident_id in ('', '../escape', 'id with spaces', 'ab\ncd', 'https://domain', 'a'*129):
            with self.subTest(incident_id=incident_id), self.assertRaises(ValueError):
                self.build(incident_id=incident_id)

    def test_reason_description_change_detected(self):
        reason = copy.deepcopy(self.reason)
        reason['description'] = '[inferred] Changed after saving'
        with self.assertRaisesRegex(ValueError, 'Backend reason'):
            self.verify(reason=reason)

    def test_mismatched_reason_id_rejected(self):
        h = copy.deepcopy(self.handoff)
        h['unpersisted_provenance']['reason_id'] = 'corr_' + '1'*64
        with self.assertRaisesRegex(ValueError, 'Reason ID mismatch'):
            self.build(h)

    def test_reject_unknown_metadata_fields(self):
        h = copy.deepcopy(self.handoff)
        h['unpersisted_provenance']['raw_ip'] = '192.0.2.10'
        with self.assertRaisesRegex(ValueError, 'metadata fields'):
            self.build(h)

    def test_reject_untrusted_matching_criteria(self):
        h = copy.deepcopy(self.handoff)
        h['unpersisted_provenance']['matching_criteria']['src_ip'] = '192.0.2.10'
        with self.assertRaisesRegex(ValueError, 'matching criteria'):
            self.build(h)

    def test_reject_invalid_gap_and_window(self):
        for field, value in [('observed_gap_seconds', -1), ('window_seconds', 0),
                             ('observed_gap_seconds', True), ('window_seconds', float('nan')),
                             ('observed_gap_seconds', 100000), ('window_seconds', 3601)]:
            h = copy.deepcopy(self.handoff)
            h['unpersisted_provenance']['matching_criteria'][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                self.build(h)

    def test_reject_unapproved_free_text_limitations(self):
        h = copy.deepcopy(self.handoff)
        h['unpersisted_provenance']['limitations'].append('Token=secret')
        with self.assertRaisesRegex(ValueError, 'limitations'):
            self.build(h)

    def test_reject_false_inferred_flag(self):
        h = copy.deepcopy(self.handoff)
        h['unpersisted_provenance']['evidence_kind'] = 'observed'
        with self.assertRaisesRegex(ValueError, 'unsupported'):
            self.build(h)

    def test_reject_unapproved_relation_type(self):
        h = copy.deepcopy(self.handoff)
        h['unpersisted_provenance']['relation_type'] = 'confirmed_attack'
        with self.assertRaisesRegex(ValueError, 'unsupported'):
            self.build(h)

    def test_reject_duplicate_and_invalid_detection_ids(self):
        for ids in (['same', 'same'], [], [None, 'det_x'], ['det_x']):
            h = copy.deepcopy(self.handoff)
            h['unpersisted_provenance']['detection_ids'] = ids
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                self.build(h)

    def test_reject_duplicate_and_invalid_event_ids(self):
        for ids in (['event']*5, [], [None]*5, ['a']*4 + ['a b']):
            h = copy.deepcopy(self.handoff)
            h['backend_reason']['event_ids'] = ids
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                self.build(h)

    def test_verification_rejects_changed_record(self):
        r = copy.deepcopy(self.record)
        r['event_ids'][0] = 'evt_modified'
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            self.verify(record=r)

    def test_verification_rejects_extra_fields(self):
        r = dict(self.record, raw_event={'secret': 'not safe'})
        with self.assertRaisesRegex(ValueError, 'unexpected'):
            self.verify(record=r)

    def test_verification_rejects_malformed_record_digest(self):
        r = dict(self.record, record_sha256='fake')
        with self.assertRaisesRegex(ValueError, 'invalid record hash'):
            self.verify(record=r)

    def test_record_is_json_serializable_without_nan(self):
        text = json.dumps(self.record, allow_nan=False, sort_keys=True)
        self.assertEqual(self.record, json.loads(text))

    def test_record_is_not_a_db_write_or_new_incident(self):
        self.assertNotIn('status', self.record)
        self.assertNotIn('start_time', self.record)
        self.assertNotIn('end_time', self.record)
        self.assertNotIn('raw_ref', self.record)


if __name__ == '__main__':
    unittest.main()
