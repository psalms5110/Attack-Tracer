import test from 'node:test';
import assert from 'node:assert/strict';
import { circleSeats, layoutAttackPath } from './attackPathLayout.js';

const between = (x, a, b) => (a < b ? a < x && x < b : x > a || x < b);
const crossings = (chords, seat) => {
  let total = 0;
  for (let i = 0; i < chords.length; i++) for (let j = i + 1; j < chords.length; j++) {
    const [a, b] = chords[i].map(n => seat[n]), [c, d] = chords[j].map(n => seat[n]);
    if (a === c || a === d || b === c || b === d) continue;
    if (between(c, a, b) !== between(d, a, b)) total++;
  }
  return total;
};

// Same shape as the synthetic demo incident: 9 entities, 11 relationships.
const pairs = [[8, 9], [1, 7], [6, 1], [5, 2], [3, 6], [5, 3], [4, 6], [5, 4], [9, 1], [3, 9], [4, 3]];
const chords = pairs.map(([a, b]) => [a - 1, b - 1]);
const graph = {
  nodes: Array.from({ length: 9 }, (_, i) => ({ node_id: 'n' + (i + 1), entity_type: 'activity' })),
  edges: pairs.map(([a, b], i) => ({
    edge_id: 'e' + String(i).padStart(2, '0'), from_node: 'n' + a, to_node: 'n' + b,
    evidence_kind: 'observed', event_ids: [], reason_id: null,
  })),
};

test('seats reduce line crossings and use every seat once', () => {
  const seat = circleSeats(9, chords);
  assert.deepEqual([...seat].sort((a, b) => a - b), [0, 1, 2, 3, 4, 5, 6, 7, 8]);
  assert.ok(crossings(chords, seat) < crossings(chords, [0, 1, 2, 3, 4, 5, 6, 7, 8]));
});

test('layout is deterministic and keeps numbering in stored ID order', () => {
  const a = layoutAttackPath(graph), b = layoutAttackPath(graph);
  assert.deepEqual(a, b);
  assert.deepEqual(a.nodes.map(n => [n.node_id, n.number]), graph.nodes.map((n, i) => [n.node_id, i + 1]));
  assert.equal(a.edges.length, graph.edges.length);
});

test('every node stays inside the canvas', () => {
  const { size, nodes } = layoutAttackPath(graph);
  for (const n of nodes) {
    assert.ok(n.x - 28 >= 0 && n.x + 28 <= size && n.y - 28 >= 0 && n.y + 28 <= size);
  }
});
