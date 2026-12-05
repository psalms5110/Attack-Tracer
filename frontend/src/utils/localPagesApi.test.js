import test from 'node:test';
import assert from 'node:assert/strict';
import {
  fetchCollectionTotal,
  fetchDetectionsPage,
  fetchIncidentsPage,
  fetchLocalDetectionDetail,
} from './resultsApi.js';

const json = (body, status = 200) => ({
  ok: status >= 200 && status < 300,
  status,
  headers: { get: () => 'application/json' },
  json: async () => body,
});

const fakeFetch = (routes) => {
  const calls = [];
  const impl = async (url, options) => {
    calls.push({ url, options });
    const hit = routes[url];
    if (!hit) return json({ error: 'nope' }, 404);
    return typeof hit === 'function' ? hit() : hit;
  };
  return { impl, calls };
};

const detection = (id, extra = {}) => ({
  schema_version: '0.1.0',
  detection_id: id,
  rule_id: 'DET-002',
  rule_version: '0.1.0',
  detected_at: '2026-10-14T15:00:02Z',
  detection_type: 'web_attack_attempt',
  severity: 'medium',
  confidence: null,
  reason: 'free text password=secret',
  event_ids: ['evt_1', 'evt_2'],
  matched_fields: { 'http.url_path': '/?token=secret' },
  assessment: 'attack_attempt',
  ...extra,
});

const incident = (id) => ({
  schema_version: '0.1.0',
  incident_id: id,
  title: 'free text title',
  status: 'candidate',
  start_time: '2026-10-14T15:00:01Z',
  end_time: '2026-10-14T15:05:00Z',
  severity: null,
  confidence: null,
  event_ids: ['evt_1', 'evt_2'],
  detection_ids: ['det_1'],
  correlation_reasons: [{ reason_id: 'r1', description: 'text', event_ids: ['evt_1'] }],
});

test('detection page keeps requested paging and drops free text', async () => {
  const { impl, calls } = fakeFetch({
    '/api/v1/detections?limit=5&offset=10': json({
      items: [detection('det_1')], total: 11, limit: 5, offset: 10,
    }),
  });
  const page = await fetchDetectionsPage({ limit: 5, offset: 10, fetchImpl: impl });
  assert.equal(calls[0].options.method, 'GET');
  assert.deepEqual([page.total, page.limit, page.offset], [11, 5, 10]);
  const [item] = page.items;
  assert.equal(item.detection_type, 'web_attack_attempt');
  assert.equal(item.rule_version, '0.1.0');
  assert.equal(item.reason, undefined);
  assert.equal(item.matched_fields, undefined);
  assert.ok(!JSON.stringify(page).includes('secret'));
});

test('incident page drops title and reason descriptions', async () => {
  const { impl } = fakeFetch({
    '/api/v1/incidents?limit=20&offset=0': json({
      items: [incident('inc_1')], total: 1, limit: 20, offset: 0,
    }),
  });
  const page = await fetchIncidentsPage({ fetchImpl: impl });
  assert.equal(page.items[0].incident_id, 'inc_1');
  assert.equal(page.items[0].reason_count, 1);
  assert.ok(!JSON.stringify(page).includes('free text'));
});

test('a page that does not echo the requested paging fails closed', async () => {
  const { impl } = fakeFetch({
    '/api/v1/incidents?limit=20&offset=20': json({ items: [], total: 1, limit: 20, offset: 0 }),
  });
  await assert.rejects(fetchIncidentsPage({ offset: 20, fetchImpl: impl }));
});

test('invalid paging is rejected before any request', async () => {
  const { impl, calls } = fakeFetch({});
  for (const [limit, offset] of [[0, 0], [101, 0], [20, -1], [1.5, 0]]) {
    await assert.rejects(fetchDetectionsPage({ limit, offset, fetchImpl: impl }));
  }
  assert.equal(calls.length, 0);
});

test('detection detail must match the requested ID', async () => {
  const { impl } = fakeFetch({
    '/api/v1/detections/det_1': json(detection('det_other')),
    '/api/v1/detections/det_2': json(detection('det_2')),
  });
  await assert.rejects(fetchLocalDetectionDetail({ detectionId: 'det_1', fetchImpl: impl }));
  const ok = await fetchLocalDetectionDetail({ detectionId: 'det_2', fetchImpl: impl });
  assert.deepEqual(ok.event_ids, ['evt_1', 'evt_2']);
  assert.equal(ok.reason, undefined);
});

test('detection with a non-code type is rejected', async () => {
  const { impl } = fakeFetch({
    '/api/v1/detections/det_1': json(detection('det_1', { detection_type: '<b>x</b>' })),
  });
  await assert.rejects(fetchLocalDetectionDetail({ detectionId: 'det_1', fetchImpl: impl }));
});

test('collection totals use limit=1 and distinguish zero from failure', async () => {
  const { impl, calls } = fakeFetch({
    '/api/v1/events?limit=1&offset=0': json({ items: [], total: 0, limit: 1, offset: 0 }),
    '/api/v1/events?limit=1&offset=0&source_type=nginx': json({ items: [{}], total: 7, limit: 1, offset: 0 }),
    '/api/v1/incidents?limit=1&offset=0': () => json({ error: 'down' }, 503),
  });
  assert.equal(await fetchCollectionTotal({ collection: 'events', fetchImpl: impl }), 0);
  assert.equal(await fetchCollectionTotal({ collection: 'events', sourceType: 'nginx', fetchImpl: impl }), 7);
  await assert.rejects(fetchCollectionTotal({ collection: 'incidents', fetchImpl: impl }));
  await assert.rejects(fetchCollectionTotal({ collection: 'events', sourceType: 'x;drop', fetchImpl: impl }));
  await assert.rejects(fetchCollectionTotal({ collection: 'users', fetchImpl: impl }));
  assert.equal(calls.length, 3);
});

test('empty page beyond a reduced total is a valid response', async () => {
  const { impl } = fakeFetch({
    '/api/v1/incidents?limit=20&offset=20': json({ items: [], total: 1, limit: 20, offset: 20 }),
  });
  const page = await fetchIncidentsPage({ offset: 20, fetchImpl: impl });
  assert.deepEqual(page, { items: [], total: 1, limit: 20, offset: 20 });
});


test('filtered list requests use server parameters and reject nonmatching items', async () => {
  const { impl } = fakeFetch({
    '/api/v1/detections?limit=20&offset=0&rule_id=DET-002&severity=medium': json({
      total: 1, limit: 20, offset: 0, items: [detection('det_1')],
    }),
    '/api/v1/detections?limit=20&offset=0&rule_id=DET-001': json({
      total: 1, limit: 20, offset: 0, items: [detection('det_1')],
    }),
    '/api/v1/incidents?limit=20&offset=0&severity=unknown&status=candidate': json({
      total: 1, limit: 20, offset: 0, items: [incident('inc_1')],
    }),
  });
  assert.equal((await fetchDetectionsPage({ filters: { severity: 'medium', rule_id: 'DET-002' }, fetchImpl: impl })).total, 1);
  await assert.rejects(fetchDetectionsPage({ filters: { rule_id: 'DET-001' }, fetchImpl: impl }));
  assert.equal((await fetchIncidentsPage({ filters: { status: 'candidate', severity: 'unknown' }, fetchImpl: impl })).total, 1);
});

test('invalid filter values fail before network access', async () => {
  const { impl, calls } = fakeFetch({});
  for (const filters of [{ rule_id: 'arbitrary' }, { severity: 'unknown' }, { status: 'candidate' }, { severity: '' }]) {
    await assert.rejects(fetchDetectionsPage({ filters, fetchImpl: impl }));
  }
  await assert.rejects(fetchIncidentsPage({ filters: { status: 'confirmed' }, fetchImpl: impl }));
  assert.equal(calls.length, 0);
});
