import test from 'node:test';
import assert from 'node:assert/strict';
import { normalizeEvidenceKind } from './evidenceKind.js';
import { buildTimelineView } from './timeline.js';
import { buildAttackPathView } from './attackPath.js';

const incident = {
  incident_id: 'inc_1',
  event_ids: ['evt_a', 'evt_b', 'evt_c'],
  correlation_reasons: [{ reason_id: 'r1', description: 'same source within window', event_ids: ['evt_a'] }],
};

/* ---------- evidence_kind ---------- */

test('only observed and inferred are recognized evidence kinds', () => {
  assert.equal(normalizeEvidenceKind('observed'), 'observed');
  assert.equal(normalizeEvidenceKind(' Inferred '), 'inferred');
  for (const value of [null, undefined, '', 'guess', 'constructor', '__proto__', 42]) {
    assert.equal(normalizeEvidenceKind(value), null, String(value));
  }
});

/* ---------- Timeline ---------- */

test('timeline keeps server order and marks equal timestamps', () => {
  const view = buildTimelineView(
    {
      incident_id: 'inc_1',
      items: [
        { event_id: 'evt_a', observed_at: '2026-10-14T15:01:00Z', label: 'A' },
        { event_id: 'evt_b', observed_at: '2026-10-14T15:01:00Z', label: 'B' },
        { event_id: 'evt_c', observed_at: '2026-10-14T15:04:00Z', label: 'C' },
      ],
    },
    incident,
  );
  assert.equal(view.status, 'ok');
  assert.deepEqual(view.items.map((i) => i.eventId), ['evt_a', 'evt_b', 'evt_c']);
  assert.deepEqual(view.items.map((i) => i.sameTimeAsPrevious), [false, true, false]);
});

test('timeline is never re-sorted on the client', () => {
  const view = buildTimelineView(
    {
      incident_id: 'inc_1',
      items: [
        { event_id: 'evt_c', observed_at: '2026-10-14T15:04:00Z' },
        { event_id: 'evt_a', observed_at: '2026-10-14T15:01:00Z' },
      ],
    },
    incident,
  );
  assert.deepEqual(view.items.map((i) => i.eventId), ['evt_c', 'evt_a']);
});

test('timeline for another incident is rejected', () => {
  const view = buildTimelineView({ incident_id: 'inc_other', items: [{ event_id: 'evt_a' }] }, incident);
  assert.equal(view.status, 'mismatch');
  assert.deepEqual(view.items, []);
});

test('timeline marks events not referenced by the incident instead of hiding them', () => {
  const view = buildTimelineView(
    { incident_id: 'inc_1', items: [{ event_id: 'evt_x', observed_at: '2026-10-14T15:00:00Z' }] },
    incident,
  );
  assert.equal(view.items[0].outsideIncident, true);
});

test('invalid times are marked and invalid items are dropped', () => {
  const view = buildTimelineView(
    {
      incident_id: 'inc_1',
      items: [
        { event_id: 'evt_a', observed_at: 'not-a-time' },
        { event_id: 'evt_b', observed_at: '2026-10-14T15:00:00Z' },
        { observed_at: '2026-10-14T14:00:00Z' },
        null,
      ],
    },
    incident,
  );
  assert.deepEqual(view.items.map((i) => [i.eventId, i.validTime]), [['evt_a', false], ['evt_b', true]]);
});

test('missing or empty timelines produce explicit states', () => {
  assert.equal(buildTimelineView(null, incident).status, 'unavailable');
  assert.equal(buildTimelineView({ incident_id: 'inc_1', items: [] }, incident).status, 'empty');
});

/* ---------- Attack Path ---------- */

const path = () => ({
  incident_id: 'inc_1',
  nodes: [
    { node_id: 'n_ip', entity_type: 'ip', label: '192.0.2.30' },
    { node_id: 'n_web', entity_type: 'service', label: 'DVWA HTTP' },
    { node_id: 'n_proc', entity_type: 'process', label: '/bin/sh' },
  ],
  edges: [
    { edge_id: 'e1', from_node: 'n_ip', to_node: 'n_web', relation: 'http_request', evidence_kind: 'observed', event_ids: ['evt_a'], reason_id: null },
    { edge_id: 'e2', from_node: 'n_web', to_node: 'n_proc', relation: 'process_execution', evidence_kind: 'inferred', event_ids: ['evt_b'], reason_id: 'r1' },
  ],
});

test('attack path keeps API relationships and places nodes left to right', () => {
  const view = buildAttackPathView(path(), incident);
  assert.equal(view.status, 'ok');
  assert.deepEqual(view.nodes.map((n) => [n.id, n.col]), [['n_ip', 0], ['n_web', 1], ['n_proc', 2]]);
  assert.equal(view.columns, 3);
  assert.equal(view.edges.length, 2);
  assert.equal(view.edges[1].reason.description, 'same source within window');
});

test('unknown evidence kinds are not treated as observed', () => {
  const p = path();
  p.edges[0].evidence_kind = 'guess';
  const view = buildAttackPathView(p, incident);
  assert.equal(view.edges[0].kind, null);
});

test('inferred edges without a reason and dangling references are flagged', () => {
  const p = path();
  p.edges[1].reason_id = null;
  p.edges.push({ edge_id: 'e3', from_node: 'n_ip', to_node: 'n_missing', evidence_kind: 'observed' });
  p.edges.push({ edge_id: 'e4', from_node: 'n_ip', to_node: 'n_web', evidence_kind: 'inferred', reason_id: 'r_missing' });
  const view = buildAttackPathView(p, incident);
  const byId = Object.fromEntries(view.edges.map((e) => [e.id, e]));
  assert.equal(byId.e2.inferredWithoutReason, true);
  assert.equal(byId.e3.missingNode, true);
  assert.equal(byId.e4.reasonNotFound, true);
});

test('cycles do not hang the layout', () => {
  const p = path();
  p.edges.push({ edge_id: 'e_back', from_node: 'n_proc', to_node: 'n_ip', evidence_kind: 'inferred', reason_id: 'r1' });
  const view = buildAttackPathView(p, incident);
  assert.ok(view.nodes.every((n) => n.col >= 0 && n.col < 3));
});

test('attack path for another incident or missing data is rejected', () => {
  assert.equal(buildAttackPathView({ ...path(), incident_id: 'inc_other' }, incident).status, 'mismatch');
  assert.equal(buildAttackPathView(null, incident).status, 'unavailable');
  assert.equal(buildAttackPathView({ incident_id: 'inc_1', nodes: [], edges: [] }, incident).status, 'empty');
});
