import test from 'node:test';
import assert from 'node:assert/strict';
import { sampleDetectionStatistics, readDetectionStatistics, detectionRatio, RULE_BUCKETS, SEVERITY_BUCKETS } from './detectionStatistics.js';
import { fetchDetectionStatistics } from './resultsApi.js';

const snapshot = () => sampleDetectionStatistics([
  { rule_id: 'DET-001', severity: 'low', reason: 'not a chart field' },
  { rule_id: 'DET-002', severity: 'critical' },
  { rule_id: 'unregistered', severity: null },
]);
const response = (body, status = 200, type = 'application/json') => ({
  ok: status === 200, status, headers: { get: () => type }, json: async () => body,
});

test('sample counts use fixed buckets, no arbitrary labels or content', () => {
  const data = snapshot();
  assert.equal(data.total, 3);
  assert.deepEqual(data.by_rule.map(x => x.rule_id), RULE_BUCKETS);
  assert.deepEqual(data.by_rule.map(x => x.count), [1, 1, 0, 0, 1]);
  assert.deepEqual(data.by_severity.map(x => x.severity), SEVERITY_BUCKETS);
  assert.deepEqual(data.by_severity.map(x => x.count), [0, 1, 0, 0, 1, 1]);
  assert.ok(!JSON.stringify(data).includes('unregistered'));
  assert.deepEqual(readDetectionStatistics(data), data);
});

test('empty statistics contain every bucket and never divide by zero', () => {
  const zero = sampleDetectionStatistics([]);
  assert.equal(zero.total, 0);
  assert.ok([...zero.by_rule, ...zero.by_severity].every(x => x.count === 0));
  assert.equal(detectionRatio(0, 0), null);
  assert.equal(detectionRatio(1, 4), 25);
});

test('reject missing, duplicate, reordered, unknown or extra fields and inconsistent totals', () => {
  const invalid = [
    { ...snapshot(), total: 4 },
    { ...snapshot(), total: Number.MAX_SAFE_INTEGER + 1 },
    { ...snapshot(), raw_ref: {} },
    { ...snapshot(), by_rule: snapshot().by_rule.slice(1) },
    { ...snapshot(), by_rule: snapshot().by_rule.reverse() },
    { ...snapshot(), by_rule: snapshot().by_rule.map((x, i) => i === 1 ? { ...x, rule_id: 'DET-001' } : x) },
    { ...snapshot(), by_rule: snapshot().by_rule.map((x, i) => i === 0 ? { ...x, rule_id: 'arbitrary' } : x) },
    { ...snapshot(), by_severity: snapshot().by_severity.map((x, i) => i === 0 ? { ...x, count: -1 } : x) },
    { ...snapshot(), by_severity: snapshot().by_severity.map((x, i) => i === 0 ? { ...x, count: true } : x) },
    { ...snapshot(), by_rule: snapshot().by_rule.map((x, i) => i === 0 ? { ...x, count: 1.5 } : x) },
    { ...snapshot(), by_rule: snapshot().by_rule.map((x, i) => i === 0 ? { ...x, reason: 'not allowed' } : x) },
  ];
  for (const body of invalid) assert.throws(() => readDetectionStatistics(body));
});

test('one same-origin GET uses a single validated aggregate response', async () => {
  const calls = [];
  const controller = new AbortController();
  const data = await fetchDetectionStatistics({
    signal: controller.signal,
    fetchImpl: async (url, options) => { calls.push({ url, options }); return response(snapshot()); },
  });
  assert.deepEqual(data, snapshot());
  assert.equal(calls.length, 1);
  assert.equal(calls[0].url, '/api/v1/statistics/detections');
  assert.equal(calls[0].options.method, 'GET');
  assert.equal(calls[0].options.credentials, 'same-origin');
  assert.equal(calls[0].options.cache, 'no-store');
  assert.equal(calls[0].options.signal, controller.signal);
});

test('HTTP, content-type, malformed body and network errors never produce sample statistics', async () => {
  for (const hit of [response({}, 404), response({}, 503), response(snapshot(), 200, 'text/html'), response({ total: 0 })]) {
    await assert.rejects(fetchDetectionStatistics({ fetchImpl: async () => hit }));
  }
  await assert.rejects(fetchDetectionStatistics({ fetchImpl: async () => { throw new Error('offline'); } }));
});
