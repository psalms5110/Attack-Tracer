import test from 'node:test';
import assert from 'node:assert/strict';
import { fetchLocalAttackPath } from './resultsApi.js';

const incident = {
  incident_id: 'inc_safe',
  event_ids: ['evt_one', 'evt_two'],
  reasons: [{ reason_id: 'reason_01', event_ids: ['evt_one', 'evt_two'] }],
};
const storedPath = {
  incident_id: 'inc_safe',
  nodes: [
    { node_id: 'node_client', entity_type: 'ip', label: 'PRIVATE-CLIENT' },
    { node_id: 'node_server', entity_type: 'service', label: 'PRIVATE-SERVER' },
    { node_id: 'node_unknown', entity_type: 'unexpected_type', label: 'PRIVATE-UNKNOWN' },
  ],
  edges: [
    {
      edge_id: 'edge_observed', from_node: 'node_client', to_node: 'node_server',
      relation: 'PRIVATE-FREE-TEXT', evidence_kind: 'observed',
      event_ids: ['evt_one'], reason_id: null,
    },
    {
      edge_id: 'edge_inferred', from_node: 'node_server', to_node: 'node_unknown',
      relation: 'PRIVATE-ATTACK-SUCCESS-CLAIM', evidence_kind: 'inferred',
      event_ids: ['evt_two'], reason_id: 'reason_01',
    },
  ],
};
const response = (body, status = 200) => ({
  ok: status >= 200 && status < 300,
  status,
  headers: { get: () => 'application/json; charset=utf-8' },
  json: async () => body,
});
const load = (body = storedPath, status = 200, opts = {}) => fetchLocalAttackPath({
  incident, fetchImpl: async () => response(body, status), ...opts,
});

test('Attack Path is an explicit same-origin read-only request with no raw labels', async () => {
  const calls = [];
  const signal = new AbortController().signal;
  const graph = await load(storedPath, 200, {
    signal,
    fetchImpl: async (url, options) => {
      calls.push({ url, options });
      return response(storedPath);
    },
  });
  assert.deepEqual(calls.map((c) => c.url), ['/api/v1/incidents/inc_safe/attack-path']);
  assert.deepEqual(calls[0].options, {
    method: 'GET', headers: { Accept: 'application/json' },
    credentials: 'same-origin', cache: 'no-store', signal,
  });
  assert.deepEqual(graph, {
    status: 'available',
    nodes: [
      { node_id: 'node_client', entity_type: 'ip' },
      { node_id: 'node_server', entity_type: 'service' },
      { node_id: 'node_unknown', entity_type: 'entity' },
    ],
    edges: [
      { edge_id: 'edge_observed', from_node: 'node_client', to_node: 'node_server',
        evidence_kind: 'observed', event_ids: ['evt_one'], reason_id: null },
      { edge_id: 'edge_inferred', from_node: 'node_server', to_node: 'node_unknown',
        evidence_kind: 'inferred', event_ids: ['evt_two'], reason_id: 'reason_01' },
    ],
  });
  assert.ok(!JSON.stringify(graph).includes('PRIVATE-'));
});

test('Attack Path 404 is an explicit missing graph, not a sample or API failure', async () => {
  assert.deepEqual(await load({ error: { message: 'PRIVATE-DETAIL' } }, 404),
    { status: 'missing', nodes: [], edges: [] });
  await assert.rejects(load({}, 503), /Local Results API request failed/);
});

test('a path with no recorded edges does not create a fake relationship', async () => {
  const graph = await load({ incident_id: 'inc_safe', nodes: storedPath.nodes, edges: [] });
  assert.equal(graph.status, 'available');
  assert.deepEqual(graph.edges, []);
});

test('wrong Incident, unknown endpoints or Event references fail closed', async () => {
  const broken = [
    { ...storedPath, incident_id: 'not_selected' },
    { ...storedPath, nodes: [...storedPath.nodes, storedPath.nodes[0]] },
    { ...storedPath, edges: [{ ...storedPath.edges[0], to_node: 'unknown_node' }] },
    { ...storedPath, edges: [{ ...storedPath.edges[0], event_ids: ['evt_other'] }] },
    { ...storedPath, edges: [{ ...storedPath.edges[0], event_ids: ['evt_one', 'evt_one'] }] },
    { ...storedPath, edges: [storedPath.edges[0], storedPath.edges[0]] },
    { ...storedPath, edges: [{ ...storedPath.edges[0], evidence_kind: 'confirmed' }] },
    { ...storedPath, edges: [{ ...storedPath.edges[0], from_node: '' }] },
    { ...storedPath, edges: [{ ...storedPath.edges[0], relation: '' }] },
    { ...storedPath, nodes: [{ ...storedPath.nodes[0], label: '' }] },
  ];
  for (const body of broken) {
    await assert.rejects(load(body), /Invalid Attack Path/);
  }
});

test('inferred edges require a matching Incident Reason and its Event evidence', async () => {
  const broken = [
    { ...storedPath.edges[1], reason_id: null },
    { ...storedPath.edges[1], reason_id: 'unrelated' },
    { ...storedPath.edges[1], event_ids: ['evt_missing'] },
  ];
  for (const edge of broken) {
    await assert.rejects(load({ ...storedPath, edges: [edge] }), /Attack Path/);
  }
  const otherReason = {
    ...incident,
    reasons: [{ reason_id: 'reason_01', event_ids: ['evt_one'] }],
  };
  await assert.rejects(load(storedPath, 200, { incident: otherReason }), /Attack Path/);
});

test('opaque IDs are URL encoded and incorrect client inputs rejected', async () => {
  const specialId = 'inc/one?two=3';
  let called = '';
  const result = await fetchLocalAttackPath({
    incident: { ...incident, incident_id: specialId },
    fetchImpl: async (url) => {
      called = url;
      return response({ ...storedPath, incident_id: specialId });
    },
  });
  assert.equal(result.status, 'available');
  assert.equal(called, '/api/v1/incidents/inc%2Fone%3Ftwo%3D3/attack-path');
  await assert.rejects(fetchLocalAttackPath({
    incident: { ...incident, event_ids: [] },
    fetchImpl: async () => { throw new Error('must not be called'); },
  }), /Invalid selected Incident/);
});

test('generated activity is an explicit safe type, with labels still discarded', async () => {
  const graph = await load({
    ...storedPath,
    nodes: storedPath.nodes.map((node, i) => i === 2
      ? { ...node, entity_type: 'activity', label: 'PRIVATE-GENERATED' } : node),
  });
  assert.equal(graph.nodes[2].entity_type, 'activity');
  assert.ok(!JSON.stringify(graph).includes('PRIVATE-'));
});
