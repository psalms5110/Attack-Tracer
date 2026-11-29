import test from 'node:test';
import assert from 'node:assert/strict';
import { readResultFilters, resultQuery, matchesResultFilters } from './resultFilters.js';

test('URL filter state is explicit and stable', () => {
  const filters = readResultFilters('detections', '?source=local&severity=medium&rule_id=DET-002');
  assert.deepEqual(filters, { rule_id: 'DET-002', severity: 'medium' });
  assert.equal(resultQuery('detections', 20, 0, filters), 'limit=20&offset=0&rule_id=DET-002&severity=medium');
  assert.deepEqual(readResultFilters('incidents', '?source=local'), {});
  for (const search of ['?rule_id=DET-001&rule_id=DET-002', '?severity=', '?severity=unknown']) {
    assert.throws(() => readResultFilters('detections', search));
  }
});
test('Other and unknown match their intended record sets', () => {
  assert.equal(matchesResultFilters('detections', { rule_id: 'DET-001' }, { rule_id: 'other' }), false);
  assert.equal(matchesResultFilters('detections', { rule_id: 'custom' }, { rule_id: 'other' }), true);
  assert.equal(matchesResultFilters('incidents', { severity: null, status: 'candidate' }, { severity: 'unknown', status: 'candidate' }), true);
  assert.equal(matchesResultFilters('incidents', { severity: null, status: 'closed' }, { severity: 'unknown', status: 'candidate' }), false);
});
