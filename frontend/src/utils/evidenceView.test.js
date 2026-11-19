import test from 'node:test';
import assert from 'node:assert/strict';
import { buildEvidenceView, toDisplayText } from './evidenceView.js';

const SECRET = 's3cr3t-value';

// Every string-bearing field carries a sensitive key=value pair or sits under
// a sensitive key, so any field that skips masking will leak SECRET.
const leakyEvent = () => ({
  schema_version: '0.1.0',
  event_id: `evt_1?token=${SECRET}`,
  timestamp: '2026-10-14T15:00:01Z',
  source_type: 'nginx',
  event_category: 'web',
  event_action: 'http_request',
  host: `web-01 session=${SECRET}`,
  user: `www-data password=${SECRET}`,
  process: `/usr/bin/mysql --password=${SECRET}`,
  src_ip: '192.0.2.30',
  src_port: 51000,
  dst_ip: null,
  dst_port: null,
  http: {
    method: 'GET',
    url_path: `/login.php?user=admin&password=${SECRET}`,
    status_code: 200,
  },
  source_fields: { flow_id: 123, session_id: SECRET, note: `api_key=${SECRET}` },
  raw_ref: { source_id: `SRC token=${SECRET}`, record_locator: `file#L1?token=${SECRET}` },
  raw_event: {
    request: `GET /?pwd=${SECRET}`,
    headers: { Cookie: `PHPSESSID=${SECRET}`, 'User-Agent': 'curl' },
  },
});

const leakyDetection = () => ({
  detection_id: 'det_1',
  rule_id: 'DET-002',
  rule_version: '0.1.0',
  reason: `matched password=${SECRET}`,
  matched_fields: {
    'http.url_path': `/vulnerabilities/sqli/?id=1&token=${SECRET}`,
    'http.cookie': SECRET,
    nested: { authorization: `Bearer ${SECRET}` },
  },
});

const collectStrings = (value, out = []) => {
  if (typeof value === 'string') out.push(value);
  else if (Array.isArray(value)) value.forEach((item) => collectStrings(item, out));
  else if (value && typeof value === 'object') {
    for (const [key, item] of Object.entries(value)) {
      out.push(key);
      collectStrings(item, out);
    }
  }
  return out;
};

test('no displayed evidence value contains the original secret', () => {
  const view = buildEvidenceView(leakyEvent(), leakyDetection());
  const leaks = collectStrings(view).filter((text) => text.includes(SECRET));
  assert.deepEqual(leaks, []);
});

test('matched fields are masked by value pattern and by sensitive key', () => {
  const view = buildEvidenceView(leakyEvent(), leakyDetection());
  const matched = Object.fromEntries(view.matchedFields);
  assert.equal(matched['http.url_path'], '/vulnerabilities/sqli/?id=1&token=[REDACTED]');
  assert.equal(matched['http.cookie'], '[REDACTED]');
  assert.equal(matched.nested.authorization, '[REDACTED]');
});

test('ordinary analysis values are preserved', () => {
  const event = leakyEvent();
  event.user = 'www-data';
  event.process = '/bin/sh';
  const view = buildEvidenceView(event, leakyDetection());
  assert.equal(view.event.user, 'www-data');
  assert.equal(view.event.process, '/bin/sh');
  assert.equal(view.event.src_ip, '192.0.2.30');
  assert.equal(view.event.src_port, 51000);
  assert.equal(view.http.method, 'GET');
  assert.equal(view.http.status_code, 200);
  assert.equal(view.detection.rule_id, 'DET-002');
});

test('input objects are not mutated', () => {
  const event = leakyEvent();
  const detection = leakyDetection();
  const before = JSON.stringify([event, detection]);
  buildEvidenceView(event, detection);
  assert.equal(JSON.stringify([event, detection]), before);
});

test('missing evidence parts produce empty states, not fake values', () => {
  assert.equal(buildEvidenceView(null, null), null);
  assert.equal(buildEvidenceView([], null), null);

  const view = buildEvidenceView(
    { event_id: 'evt_2', http: null, raw_ref: null, raw_event: null },
    null,
  );
  assert.equal(view.detection, null);
  assert.deepEqual(view.matchedFields, []);
  assert.deepEqual(view.sourceFields, []);
  assert.equal(view.http, null);
  assert.equal(view.rawRef, null);
  assert.equal(view.rawText, null);
  assert.equal(view.rawEntries, null);
});

test('string raw events are masked before display', () => {
  const event = leakyEvent();
  event.raw_event = `192.0.2.30 - - "GET /login?password=${SECRET} HTTP/1.1" 200`;
  const view = buildEvidenceView(event, null);
  assert.ok(!view.rawText.includes(SECRET));
  assert.ok(view.rawText.includes('password=[REDACTED]'));
  assert.equal(view.rawEntries, null);
});

test('toDisplayText keeps missing values distinguishable', () => {
  assert.equal(toDisplayText(null), null);
  assert.equal(toDisplayText(undefined), null);
  assert.equal(toDisplayText(''), null);
  assert.equal(toDisplayText(0), '0');
  assert.equal(toDisplayText({ a: 1 }), '{"a":1}');
});