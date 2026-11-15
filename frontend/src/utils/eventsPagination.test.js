import test from 'node:test';
import assert from 'node:assert/strict';
import { buildEventsQuery } from './buildEventsQuery.js';
import { withEventsOffset, eventsPageNavigation } from './eventsPagination.js';

test('pagination preserves every existing filter and page size', () => {
  const query = buildEventsQuery({
    source_type: 'nginx',
    from: '2026-10-14T12:00:00Z',
    to: '2026-10-14T14:00:00Z',
    src_ip: '192.0.2.10',
  }, { limit: 20, offset: 0 });
  const next = new URLSearchParams(withEventsOffset(query, 20));
  assert.equal(next.get('source_type'), 'nginx');
  assert.equal(next.get('from'), '2026-10-14T12:00:00Z');
  assert.equal(next.get('to'), '2026-10-14T14:00:00Z');
  assert.equal(next.get('src_ip'), '192.0.2.10');
  assert.equal(next.get('limit'), '20');
  assert.equal(next.get('offset'), '20');
  assert.equal(new URLSearchParams(query).get('offset'), '0');
});

test('applying or resetting EventFilter resets the offset to zero', () => {
  const old = withEventsOffset(buildEventsQuery({ source_type: 'nginx' }), 40);
  assert.equal(new URLSearchParams(old).get('offset'), '40');
  const apply = buildEventsQuery({ source_type: 'auditd' });
  const reset = buildEventsQuery({});
  assert.equal(new URLSearchParams(apply).get('offset'), '0');
  assert.equal(new URLSearchParams(reset).get('offset'), '0');
  assert.equal(new URLSearchParams(apply).get('source_type'), 'auditd');
  assert.equal(new URLSearchParams(reset).has('source_type'), false);
});

test('first page has Next but no Previous when more Events exist', () => {
  assert.deepEqual(eventsPageNavigation({ total: 45, limit: 20, offset: 0 }), {
    page: 1, hasPrevious: false, hasNext: true, previousOffset: 0, nextOffset: 20,
  });
});

test('middle and last pages have correct navigation boundaries', () => {
  assert.deepEqual(eventsPageNavigation({ total: 45, limit: 20, offset: 20 }), {
    page: 2, hasPrevious: true, hasNext: true, previousOffset: 0, nextOffset: 40,
  });
  assert.deepEqual(eventsPageNavigation({ total: 45, limit: 20, offset: 40 }), {
    page: 3, hasPrevious: true, hasNext: false, previousOffset: 20, nextOffset: 60,
  });
});

test('empty page or changed result count never triggers infinite Next requests', () => {
  const first = eventsPageNavigation({ total: 0, limit: 20, offset: 0 });
  assert.equal(first.hasNext, false);
  assert.equal(first.hasPrevious, false);
  const stale = eventsPageNavigation({ total: 5, limit: 20, offset: 20 });
  assert.equal(stale.hasNext, false);
  assert.equal(stale.hasPrevious, true);
});

test('invalid offsets fail before constructing URLs', () => {
  assert.throws(() => withEventsOffset('limit=20', -1), /Invalid Events page offset/);
  assert.throws(() => withEventsOffset('limit=20', 0.5), /Invalid Events page offset/);
  assert.throws(() => eventsPageNavigation({ total: -1, limit: 20, offset: 0 }), /Invalid Events pagination/);
  assert.throws(() => eventsPageNavigation({ total: 1, limit: 0, offset: 0 }), /Invalid Events pagination/);
});
