import test from 'node:test';
import assert from 'node:assert/strict';
import { buildEventsQuery } from './buildEventsQuery.js';
import { fetchEventsPage, validateEventsPage } from './eventsApi.js';

const event = {
  schema_version: '0.1.0', event_id: 'evt_test', timestamp: '2026-10-14T12:48:02Z',
  source_type: 'nginx', event_category: 'web', event_action: 'http_request',
  host: null, user: null, process: null, src_ip: '192.0.2.10', src_port: null,
  dst_ip: null, dst_port: 80, http: { method: 'GET', url_path: '/', status_code: 200 },
};
const page = { items: [event], total: 1, limit: 20, offset: 0 };
const response = (body, { status = 200, type = 'application/json; charset=utf-8' } = {}) => ({
  ok: status >= 200 && status < 300, status,
  headers: { get: () => type },
  json: async () => body,
});

test('valid API Event page is displayed without changing field meaning', () => {
  assert.deepEqual(validateEventsPage(page), page);
});

test('raw logs and evidence fields from an unexpected response are not forwarded', () => {
  const unsafe = {
    ...event,
    raw_ref: { record_locator: 'private/path' },
    raw_event: { password: 'private-secret' },
    source_fields: { Cookie: 'private-session' },
  };
  const output = validateEventsPage({ ...page, items: [unsafe] });
  assert.deepEqual(output.items, [event]);
  assert.ok(!JSON.stringify(output).includes('private-'));
});

test('a failed API call never silently substitutes the sample dataset', async () => {
  await assert.rejects(
    fetchEventsPage({ fetchImpl: async () => response({ error: 'unavailable' }, { status: 503 }) }),
    /request failed/,
  );
});

test('a Vite HTML fallback is rejected instead of being shown as API data', async () => {
  await assert.rejects(
    fetchEventsPage({ fetchImpl: async () => response('<html>fallback</html>', { type: 'text/html' }) }),
    /content type/,
  );
});

test('invalid JSON and invalid page shape fail closed', async () => {
  await assert.rejects(
    fetchEventsPage({ fetchImpl: async () => ({ ...response(null), json: async () => { throw Error('raw private details'); } }) }),
    /Invalid Events API JSON/,
  );
  assert.throws(() => validateEventsPage({ ...page, total: -1 }), /Invalid Events API page/);
  assert.throws(() => validateEventsPage({ ...page, items: 'not an array' }), /Invalid Events API page/);
  assert.throws(() => validateEventsPage({ ...page, limit: 0 }), /Invalid Events API page/);
});

test('malformed or unsupported events never enter the EventTable', () => {
  assert.throws(() => validateEventsPage({ ...page, items: [{ ...event, schema_version: '2.0.0' }] }), /Invalid Event/);
  assert.throws(() => validateEventsPage({ ...page, items: [{ ...event, src_port: '80' }] }), /Invalid Event/);
  assert.throws(() => validateEventsPage({ ...page, items: [{ ...event, http: { ...event.http, status_code: 99 } }] }), /Invalid Event/);
  assert.throws(() => validateEventsPage({ ...page, items: [{ ...event, event_id: '' }] }), /Invalid Event/);
});

test('empty valid API pages remain empty and are not replaced by samples', () => {
  assert.deepEqual(validateEventsPage({ items: [], total: 0, limit: 20, offset: 0 }).items, []);
});

test('fetch uses same-origin GET, correct filters, and caller cancellation', async () => {
  const signal = new AbortController().signal;
  const query = buildEventsQuery({ source_type: 'nginx', src_ip: '192.0.2.10' });
  let called;
  const data = await fetchEventsPage({
    query, signal,
    fetchImpl: async (url, options) => {
      called = { url, options };
      return response(page);
    },
  });
  assert.equal(data.items.length, 1);
  assert.equal(called.url, '/api/v1/events?' + query);
  assert.equal(called.options.method, 'GET');
  assert.equal(called.options.credentials, 'same-origin');
  assert.equal(called.options.signal, signal);
});

test('unexpected response body error messages are not included in displayed errors', async () => {
  await assert.rejects(
    fetchEventsPage({ fetchImpl: async () => response({ detail: 'private-token' }, { status: 401 }) }),
    (error) => error.message === 'Events API request failed',
  );
});
