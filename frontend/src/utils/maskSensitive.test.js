import test from 'node:test';
import assert from 'node:assert/strict';
import { maskSensitive } from './maskSensitive.js';

test('serialized JSON evidence masks nested sensitive properties', () => {
  const input = JSON.stringify({
    http: { url: '/vulnerabilities/sqli/?id=1&token=private-query' },
    headers: { Authorization: 'Bearer private-auth', Cookie: 'sid=private-cookie' },
    nested: [{ session_id: 'private-session' }, { api_key: 'private-api-key' }],
  });
  const masked = maskSensitive(input);
  const output = JSON.parse(masked);
  assert.equal(output.headers.Authorization, '[REDACTED]');
  assert.equal(output.headers.Cookie, '[REDACTED]');
  assert.equal(output.nested[0].session_id, '[REDACTED]');
  assert.equal(output.nested[1].api_key, '[REDACTED]');
  assert.match(output.http.url, /token=\[REDACTED\]/);
  for (const secret of ['private-query', 'private-auth', 'private-cookie', 'private-session', 'private-api-key']) {
    assert.ok(!masked.includes(secret));
  }
});

test('plain log strings and URL query pairs mask keyed values', () => {
  assert.equal(maskSensitive('token=private-token'), 'token=[REDACTED]');
  assert.equal(maskSensitive('/?token=private-url&id=1'), '/?token=[REDACTED]&id=1');
  assert.equal(maskSensitive('Authorization: Bearer private'), 'Authorization: [REDACTED] Bearer private');
});

test('arrays, objects and source fields are redacted recursively without mutation', () => {
  const input = {
    headers: [{ session: 'private-1' }, { notes: 'api_key=private-2' }],
    cookieHeader: 'private-3',
    method: 'GET',
  };
  const before = JSON.parse(JSON.stringify(input));
  const output = maskSensitive(input);
  assert.equal(output.headers[0].session, '[REDACTED]');
  assert.equal(output.headers[1].notes, 'api_key=[REDACTED]');
  assert.equal(output.cookieHeader, '[REDACTED]');
  assert.equal(output.method, 'GET');
  assert.deepEqual(input, before);
});

test('valid JSON arrays sanitize nested members', () => {
  const masked = maskSensitive('[{"token":"private-token"},{"path":"/?cookie=private-cookie"}]');
  const values = JSON.parse(masked);
  assert.equal(values[0].token, '[REDACTED]');
  assert.equal(values[1].path, '/?cookie=[REDACTED]');
});

test('ordinary evidence and missing values are preserved', () => {
  assert.equal(maskSensitive('/vulnerabilities/sqli/?id=1%27'), '/vulnerabilities/sqli/?id=1%27');
  assert.equal(maskSensitive('GET / HTTP/1.1'), 'GET / HTTP/1.1');
  assert.equal(maskSensitive(null), null);
  assert.equal(maskSensitive(200), 200);
});
