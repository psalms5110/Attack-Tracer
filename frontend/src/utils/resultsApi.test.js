import test from 'node:test';
import assert from 'node:assert/strict';
import { fetchIncidentTimeline, fetchResultsOverview } from './resultsApi.js';

const detection = {
  schema_version: '0.1.0', detection_id: 'ci_det_01', rule_id: 'DET-002',
  rule_version: '0.1.0', detected_at: '2026-10-14T12:25:00Z',
  detection_type: 'web_attack_attempt', severity: 'low', confidence: null,
  reason: 'PRIVATE-REASON', event_ids: ['ci_evt_1'],
  matched_fields: { token: 'PRIVATE-TOKEN' }, assessment: 'suspicious_activity',
};
const incident = {
  schema_version: '0.1.0', incident_id: 'ci_inc_01',
  title: 'PRIVATE-TITLE', status: 'candidate',
  start_time: '2026-10-14T12:25:00Z', end_time: '2026-10-14T12:25:00Z',
  severity: null, confidence: null,
  event_ids: ['ci_evt_1'], detection_ids: ['ci_det_01'],
  correlation_reasons: [{
    reason_id: 'ci_reason_01', description: 'PRIVATE-REASON-DESC',
    event_ids: ['ci_evt_1'],
  }],
};
const timeline = {
  incident_id: 'ci_inc_01',
  items: [{
    event_id: 'ci_evt_1', observed_at: '2026-10-14T12:25:00Z',
    event_category: 'web', label: 'PRIVATE-LABEL',
  }],
};
const page = (item) => ({ items: [item], total: 1, limit: 20, offset: 0 });
const response = (body, { status = 200, type = 'application/json; charset=utf-8' } = {}) => ({
  ok: status >= 200 && status < 300,
  headers: { get: () => type },
  json: async () => body,
});
const fixtureFetch = async (url) => response(
  url.startsWith('/api/v1/detections') ? page(detection) : page(incident),
);

test('fetches opt-in results via same-origin GET and strips sensitive fields', async () => {
  const requests = [];
  const signal = new AbortController().signal;
  const data = await fetchResultsOverview({
    signal,
    fetchImpl: async (url, options) => {
      requests.push({ url, options });
      return fixtureFetch(url);
    },
  });
  assert.equal(data.detections.total, 1);
  assert.equal(data.incidents.total, 1);
  assert.deepEqual(data.detections.items[0].event_ids, ['ci_evt_1']);
  assert.equal(data.incidents.items[0].reason_count, 1);
  assert.equal(data.incidents.items[0].status, 'candidate');
  assert.ok(!JSON.stringify(data).includes('PRIVATE-'));
  assert.deepEqual(requests.map((x) => x.url).sort(), [
    '/api/v1/detections?limit=20&offset=0',
    '/api/v1/incidents?limit=20&offset=0',
  ]);
  for (const { options } of requests) {
    assert.equal(options.method, 'GET');
    assert.equal(options.credentials, 'same-origin');
    assert.equal(options.signal, signal);
    assert.equal(options.cache, 'no-store');
  }
});

test('empty valid result pages stay empty without any mock substitution', async () => {
  const value = await fetchResultsOverview({
    fetchImpl: async () => response({ items: [], total: 0, limit: 20, offset: 0 }),
  });
  assert.deepEqual(value.detections, { items: [], total: 0 });
  assert.deepEqual(value.incidents, { items: [], total: 0 });
});

test('invalid page and reference contracts fail closed', async () => {
  for (const broken of [
    { ...incident, status: 'confirmed' },
    { ...incident, correlation_reasons: [{ ...incident.correlation_reasons[0], event_ids: ['missing'] }] },
    { ...incident, event_ids: ['ci_evt_1', 'ci_evt_1'] },
  ]) {
    await assert.rejects(fetchResultsOverview({
      fetchImpl: async (url) => response(url.startsWith('/api/v1/detections')
        ? page(detection) : page(broken)),
    }), /Invalid Incident/);
  }
  await assert.rejects(fetchResultsOverview({
    fetchImpl: async (url) => response(url.startsWith('/api/v1/detections')
      ? page({ ...detection, severity: 'extreme' }) : page(incident)),
  }), /Invalid Detection/);
  await assert.rejects(fetchResultsOverview({
    fetchImpl: async () => response({ items: [], total: 0, limit: 100, offset: 0 }),
  }), /Invalid Results API page/);
});

test('HTTP failure, HTML fallback and invalid JSON do not leak a response body', async () => {
  await assert.rejects(fetchResultsOverview({
    fetchImpl: async () => response({ token: 'PRIVATE-TOKEN' }, { status: 503 }),
  }), (error) => error.message === 'Local Results API request failed');
  await assert.rejects(fetchResultsOverview({
    fetchImpl: async () => response('<html>private</html>', { type: 'text/html' }),
  }), /content type/);
  await assert.rejects(fetchResultsOverview({
    fetchImpl: async () => ({ ...response(null), json: async () => {
      throw Error('PRIVATE-TOKEN');
    } }),
  }), (error) => error.message === 'Invalid Results API JSON');
});

test('Timeline must match selected Incident and never forwards free-text label', async () => {
  const selected = (await fetchResultsOverview({ fetchImpl: fixtureFetch })).incidents.items[0];
  const urls = [];
  const value = await fetchIncidentTimeline({
    incident: selected,
    fetchImpl: async (url) => {
      urls.push(url);
      return response(timeline);
    },
  });
  assert.deepEqual(urls, ['/api/v1/incidents/ci_inc_01/timeline']);
  assert.deepEqual(value.items, [{
    event_id: 'ci_evt_1', observed_at: '2026-10-14T12:25:00Z',
    event_category: 'web',
  }]);
  assert.ok(!JSON.stringify(value).includes('PRIVATE-'));
  for (const invalid of [
    { ...timeline, incident_id: 'another_incident' },
    { ...timeline, items: [{ ...timeline.items[0], event_id: 'unknown' }] },
    { ...timeline, items: [] },
    { ...timeline, items: [...timeline.items, ...timeline.items] },
  ]) {
    await assert.rejects(fetchIncidentTimeline({
      incident: selected,
      fetchImpl: async () => response(invalid),
    }), /Invalid Timeline|Incomplete/);
  }
});
