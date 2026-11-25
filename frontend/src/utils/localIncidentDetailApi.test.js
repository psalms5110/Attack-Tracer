import test from 'node:test';
import assert from 'node:assert/strict';
import { fetchIncidentTimeline, fetchLocalIncidentDetail } from './resultsApi.js';

const incident = {
  schema_version: '0.1.0',
  incident_id: 'inc_local_01',
  title: 'PRIVATE-TITLE password=secret',
  status: 'candidate',
  start_time: '2026-10-14T12:00:00Z',
  end_time: '2026-10-14T12:01:00Z',
  severity: null,
  confidence: null,
  event_ids: ['evt_1', 'evt_2'],
  detection_ids: ['det_1'],
  correlation_reasons: [{
    reason_id: 'reason_1',
    description: 'PRIVATE-REASON cookie=secret',
    event_ids: ['evt_1', 'evt_2'],
  }],
  raw_event: { password: 'PRIVATE-RAW' },
  arbitrary: 'PRIVATE-ARBITRARY',
};

const response = (body, { status = 200, type = 'application/json; charset=utf-8' } = {}) => ({
  ok: status >= 200 && status < 300,
  headers: { get: () => type },
  json: async () => body,
});

test('local detail uses exact ID, same-origin read-only GET, and safe projection', async () => {
  const requests = [];
  const signal = new AbortController().signal;
  const result = await fetchLocalIncidentDetail({
    incidentId: 'inc_local_01',
    signal,
    fetchImpl: async (url, options) => {
      requests.push({ url, options });
      return response(incident);
    },
  });
  assert.equal(requests.length, 1);
  assert.equal(requests[0].url, '/api/v1/incidents/inc_local_01');
  assert.deepEqual(requests[0].options, {
    method: 'GET',
    headers: { Accept: 'application/json' },
    credentials: 'same-origin',
    cache: 'no-store',
    signal,
  });
  assert.deepEqual(result, {
    incident_id: 'inc_local_01',
    status: 'candidate',
    start_time: '2026-10-14T12:00:00Z',
    end_time: '2026-10-14T12:01:00Z',
    severity: null,
    confidence: null,
    event_ids: ['evt_1', 'evt_2'],
    detection_ids: ['det_1'],
    reason_count: 1,
    reasons: [{ reason_id: 'reason_1', event_ids: ['evt_1', 'evt_2'] }],
  });
  assert.ok(!JSON.stringify(result).includes('PRIVATE-'));
});

test('local detail encodes opaque IDs and requires exact response identity', async () => {
  const oddId = 'inc/../?x=1';
  let path;
  const valid = await fetchLocalIncidentDetail({
    incidentId: oddId,
    fetchImpl: async (url) => {
      path = url;
      return response({ ...incident, incident_id: oddId });
    },
  });
  assert.equal(path, '/api/v1/incidents/inc%2F..%2F%3Fx%3D1');
  assert.equal(valid.incident_id, oddId);

  await assert.rejects(fetchLocalIncidentDetail({
    incidentId: oddId,
    fetchImpl: async () => response(incident),
  }), /Incident ID does not match/);
  await assert.rejects(fetchLocalIncidentDetail({
    incidentId: ' ',
    fetchImpl: async () => { throw Error('must not request'); },
  }), /Invalid Incident ID/);
});

test('invalid status, references, reason contract and time range fail closed', async () => {
  const broken = [
    { ...incident, status: 'confirmed' },
    { ...incident, event_ids: ['evt_1', 'evt_1'] },
    { ...incident, correlation_reasons: [{
      ...incident.correlation_reasons[0], event_ids: ['evt_missing'],
    }] },
    { ...incident, correlation_reasons: [{
      ...incident.correlation_reasons[0], description: '',
    }] },
    { ...incident, end_time: '2026-10-14T11:59:00Z' },
  ];
  for (const invalid of broken) {
    await assert.rejects(fetchLocalIncidentDetail({
      incidentId: 'inc_local_01',
      fetchImpl: async () => response(invalid),
    }), /Invalid Incident/);
  }
});

test('HTTP errors, HTML fallback, and invalid JSON never substitute a sample or leak raw error', async () => {
  for (const status of [404, 503]) {
    await assert.rejects(fetchLocalIncidentDetail({
      incidentId: 'inc_local_01',
      fetchImpl: async () => response({ secret: 'PRIVATE-HTTP-ERROR' }, { status }),
    }), (error) => error.message === 'Local Results API request failed');
  }
  await assert.rejects(fetchLocalIncidentDetail({
    incidentId: 'inc_local_01',
    fetchImpl: async () => response('<html>PRIVATE-FALLBACK</html>', { type: 'text/html' }),
  }), /content type/);
  await assert.rejects(fetchLocalIncidentDetail({
    incidentId: 'inc_local_01',
    fetchImpl: async () => ({ ...response(null), json: async () => {
      throw Error('PRIVATE-PARSE-ERROR');
    } }),
  }), (error) => error.message === 'Invalid Results API JSON');
});

test('projected local detail feeds verified Timeline without free-text labels', async () => {
  const selected = await fetchLocalIncidentDetail({
    incidentId: 'inc_local_01',
    fetchImpl: async () => response(incident),
  });
  const timeline = await fetchIncidentTimeline({
    incident: selected,
    fetchImpl: async () => response({
      incident_id: selected.incident_id,
      items: [{
        event_id: 'evt_1', observed_at: '2026-10-14T12:00:00Z',
        event_category: 'network', label: 'PRIVATE-LABEL-ONE',
      }, {
        event_id: 'evt_2', observed_at: '2026-10-14T12:01:00Z',
        event_category: 'web', label: 'PRIVATE-LABEL-TWO',
      }],
    }),
  });
  assert.deepEqual(timeline.items.map((i) => i.event_id), ['evt_1', 'evt_2']);
  assert.ok(!JSON.stringify(timeline).includes('PRIVATE-'));
  await assert.rejects(fetchIncidentTimeline({
    incident: selected,
    fetchImpl: async () => response({
      incident_id: selected.incident_id, items: [{
        event_id: 'evt_unrelated', observed_at: '2026-10-14T12:00:00Z',
        event_category: 'network', label: 'PRIVATE-LABEL',
      }],
    }),
  }), /Invalid Timeline/);
});
