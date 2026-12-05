import test from 'node:test';
import assert from 'node:assert/strict';
import { fetchIncidentStatusCounts } from './incidentStatusCounts.js';
import { filterDefinitions, readResultFilters } from './resultFilters.js';

const statuses = filterDefinitions('incidents').find((d) => d.key === 'status').values;
const statusOf = (filters) => statuses.find(
  (s) => JSON.stringify(filters) === JSON.stringify(readResultFilters('incidents', new URLSearchParams({ status: s }))),
);

test('one limit=1 request per status, using the Incidents page filter objects', async () => {
  const calls = [];
  const signal = new AbortController().signal;
  const rows = await fetchIncidentStatusCounts({
    signal,
    fetchPage: async (args) => { calls.push(args); return { total: 1, items: [] }; },
  });
  assert.equal(calls.length, statuses.length);
  for (const call of calls) {
    assert.equal(call.limit, 1);
    assert.equal(call.offset, 0);
    assert.equal(call.signal, signal);
    assert.ok(statusOf(call.filters), 'filters must match a real status filter');
  }
  assert.deepEqual(rows.map((r) => r.status), statuses);
  assert.ok(rows.every((r) => r.count === 1 && typeof r.label === 'string' && r.label.length > 0));
});

test('a single failed status request fails the whole breakdown (no partial chips)', async () => {
  const failing = statuses[statuses.length - 1];
  await assert.rejects(fetchIncidentStatusCounts({
    fetchPage: async ({ filters }) => {
      if (statusOf(filters) === failing) throw new Error('503');
      return { total: 2, items: [] };
    },
  }));
});

test('invalid totals are rejected instead of being shown as counts', async () => {
  for (const bad of [-1, 1.5, '3', null, undefined]) {
    await assert.rejects(fetchIncidentStatusCounts({ fetchPage: async () => ({ total: bad, items: [] }) }));
  }
});

test('zero is a valid count, distinct from failure', async () => {
  const rows = await fetchIncidentStatusCounts({ fetchPage: async () => ({ total: 0, items: [] }) });
  assert.ok(rows.every((r) => r.count === 0));
});
