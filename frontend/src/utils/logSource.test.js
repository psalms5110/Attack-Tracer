import test from 'node:test';
import assert from 'node:assert/strict';
import { buildSourceDistribution, isLogSourceType, sampleSourceCounts } from './logSource.js';

test('ratios use the same total when parts add up', () => {
  const view = buildSourceDistribution(10, { suricata: 6, nginx: 3, auditd: 1 });
  assert.equal(view.status, 'ok');
  assert.equal(view.ratios, true);
  assert.deepEqual(view.rows.map((r) => [r.type, r.count, r.ratio]), [
    ['suricata', 6, 0.6], ['nginx', 3, 0.3], ['auditd', 1, 0.1],
  ]);
  assert.equal(view.rows[0].width, 1);
});

test('a total of zero is empty and has no ratios', () => {
  const view = buildSourceDistribution(0, { suricata: 0, nginx: 0, auditd: 0 });
  assert.equal(view.status, 'empty');
  assert.equal(view.ratios, false);
  assert.ok(view.rows.every((r) => r.ratio === null && r.count === 0));
});

test('ratios are omitted when the parts do not match the total', () => {
  const view = buildSourceDistribution(10, { suricata: 6, nginx: 3, auditd: 2 });
  assert.equal(view.ratios, false);
  assert.equal(view.mismatch, true);
  assert.ok(view.rows.every((r) => r.ratio === null));
});

test('missing or invalid counts are rejected instead of shown as zero', () => {
  assert.equal(buildSourceDistribution(10, { suricata: 6, nginx: 3 }).status, 'invalid');
  assert.equal(buildSourceDistribution(-1, { suricata: 0, nginx: 0, auditd: 0 }).status, 'invalid');
  assert.equal(buildSourceDistribution(1, { suricata: 1.5, nginx: 0, auditd: 0 }).status, 'invalid');
  assert.equal(buildSourceDistribution(1, null).status, 'invalid');
});

test('sample counts only count known source types', () => {
  assert.deepEqual(
    sampleSourceCounts([{ source_type: 'nginx' }, { source_type: 'nginx' }, { source_type: 'other' }, null]),
    { suricata: 0, nginx: 2, auditd: 0 },
  );
  assert.equal(isLogSourceType('auditd'), true);
  assert.equal(isLogSourceType('constructor'), false);
});
