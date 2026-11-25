import test from 'node:test';
import assert from 'node:assert/strict';
import { fetchLocalEventDetail, fetchLocalEvidenceMetadata } from './eventsApi.js';
import { localEventPath } from './routes.js';

const event = {
  schema_version: '0.1.0', event_id: 'evt_opaque_01',
  timestamp: '2026-10-14T12:25:00Z', source_type: 'nginx',
  event_category: 'web', event_action: 'http_request',
  host: null, user: null, process: null,
  src_ip: '192.0.2.10', src_port: null,
  dst_ip: null, dst_port: 80,
  http: { method: 'GET', url_path: '/', status_code: 200 },
};
const evidence = {
  event_id: 'evt_opaque_01', source_type: 'nginx',
  has_raw_reference: true, has_redacted_record: true,
  redacted: true,
};
const response = (data, { status = 200, type = 'application/json; charset=utf-8' } = {}) => ({
  ok: status >= 200 && status < 300,
  status,
  headers: { get: () => type },
  json: async () => data,
});

test('explicit local detail path safely encodes opaque ID and retains sample default', () => {
  assert.equal(localEventPath('evt_opaque_01'), '/events/evt_opaque_01?source=local');
  assert.equal(localEventPath('evt/?id=one'), '/events/evt%2F%3Fid%3Done?source=local');
  assert.equal(localEventPath(''), null);
});

test('local detail uses same-origin GET and projects EventView safe fields only', async () => {
  let called;
  const signal = new AbortController().signal;
  const loaded = await fetchLocalEventDetail({
    eventId: 'evt_opaque_01', signal,
    fetchImpl: async (url, options) => {
      called = { url, options };
      return response({
        ...event,
        raw_ref: { secret: 'PRIVATE-REF' },
        raw_event: { cookie: 'PRIVATE-COOKIE' },
        source_fields: { api_key: 'PRIVATE-KEY' },
      });
    },
  });
  assert.equal(called.url, '/api/v1/events/evt_opaque_01');
  assert.deepEqual(called.options, {
    method: 'GET', credentials: 'same-origin',
    headers: { Accept: 'application/json' }, cache: 'no-store', signal,
  });
  assert.deepEqual(loaded, {
    event_id: event.event_id, timestamp: event.timestamp,
    source_type: event.source_type, event_category: event.event_category,
  });
  assert.ok(!JSON.stringify(loaded).includes('PRIVATE-'));
});

test('Evidence requires explicit lookup, checks Event identity and never retains raw content', async () => {
  let called;
  const signal = new AbortController().signal;
  const metadata = await fetchLocalEvidenceMetadata({
    event, signal,
    fetchImpl: async (url, options) => {
      called = { url, options };
      return response(evidence);
    },
  });
  assert.equal(called.url, '/api/v1/events/evt_opaque_01/evidence/metadata');
  assert.equal(called.options.method, 'GET');
  assert.equal(called.options.credentials, 'same-origin');
  assert.equal(called.options.cache, 'no-store');
  assert.equal(called.options.signal, signal);
  assert.deepEqual(metadata, {
    event_id: 'evt_opaque_01', source_type: 'nginx',
    redacted: true, has_raw_reference: true, has_redacted_record: true,
  });
  assert.ok(!JSON.stringify(metadata).includes('PRIVATE-'));
  assert.ok(!Object.hasOwn(metadata, 'raw_ref'));
  assert.ok(!Object.hasOwn(metadata, 'redacted_raw_event'));
});

test('null raw record and empty raw_ref are distinct metadata states', async () => {
  const metadata = await fetchLocalEvidenceMetadata({
    event,
    fetchImpl: async () => response({
      ...evidence, has_redacted_record: false, has_raw_reference: false, redacted: false,
    }),
  });
  assert.equal(metadata.has_raw_reference, false);
  assert.equal(metadata.has_redacted_record, false);
  assert.equal(metadata.redacted, false);
});

test('Evidence refuses wrong identity, malformed source and untrusted shapes', async () => {
  const broken = [
    { ...evidence, event_id: 'other' },
    { ...evidence, source_type: 'suricata' },
    { ...evidence, has_raw_reference: null },
    { ...evidence, has_redacted_record: 'true' },
    { ...evidence, redacted: 'true' },
    { ...evidence, raw_ref: { record_locator: 'PRIVATE-REF' } },
    { ...evidence, redacted_raw_event: { password: 'PRIVATE-LOG' } },
    Object.fromEntries(Object.entries(evidence).filter(([key]) => key !== 'redacted')),
  ];
  for (const invalid of broken) {
    await assert.rejects(fetchLocalEvidenceMetadata({
      event,
      fetchImpl: async () => response(invalid),
    }), /Invalid Evidence API response/);
  }
});

test('HTTP errors, HTML fallback and invalid JSON are safe failures', async () => {
  for (const status of [401, 403, 404, 503]) {
    await assert.rejects(fetchLocalEvidenceMetadata({
      event, fetchImpl: async () => response({ detail: 'PRIVATE-HTTP-ERROR' }, { status }),
    }), (error) => error.message === 'Local Event API request failed');
  }
  await assert.rejects(fetchLocalEventDetail({
    eventId: 'evt_opaque_01',
    fetchImpl: async () => response('<html>PRIVATE-FALLBACK</html>', { type: 'text/html' }),
  }), /Invalid Local Event API content type/);
  await assert.rejects(fetchLocalEvidenceMetadata({
    event,
    fetchImpl: async () => ({
      ...response(null), json: async () => { throw Error('PRIVATE-PARSER-ERROR'); },
    }),
  }), (error) => error.message === 'Invalid Local Event API JSON');
});

test('Event detail identity mismatch rejects instead of substituting sample', async () => {
  await assert.rejects(fetchLocalEventDetail({
    eventId: 'evt_opaque_01',
    fetchImpl: async () => response({ ...event, event_id: 'another_id' }),
  }), /Local Event identity mismatch/);
  await assert.rejects(fetchLocalEventDetail({
    eventId: ' ',
    fetchImpl: async () => { throw Error('must not fetch'); },
  }), /Invalid selected Event ID/);
  await assert.rejects(fetchLocalEvidenceMetadata({
    event: { ...event, source_type: 'invalid' },
    fetchImpl: async () => { throw Error('must not fetch'); },
  }), /Invalid Event for Evidence lookup/);
});
