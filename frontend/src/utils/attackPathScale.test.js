import test from 'node:test';
import assert from 'node:assert/strict';
import { layoutAttackPath, MAX_GRAPH_NODES, MAX_GRAPH_EDGES } from './attackPathLayout.js';

// Synthetic graphs only. IDs sort in creation order (zero-padded).
const pad = (n) => String(n).padStart(3, '0');
function graph(nodeCount, edgeCount, { selfLoops = false } = {}) {
  const nodes = Array.from({ length: nodeCount }, (_, i) => ({ node_id: 'n' + pad(i), entity_type: 'activity' }));
  const edges = Array.from({ length: edgeCount }, (_, i) => {
    const from = i % nodeCount;
    const to = selfLoops ? from : (i * 7 + 3) % nodeCount === from ? (from + 1) % nodeCount : (i * 7 + 3) % nodeCount;
    return {
      edge_id: 'e' + pad(i), from_node: 'n' + pad(from), to_node: 'n' + pad(to),
      evidence_kind: i % 3 === 0 ? 'inferred' : 'observed', event_ids: ['ev' + pad(i)], reason_id: i % 3 === 0 ? 'r' + pad(i) : null,
    };
  });
  return { nodes, edges };
}

// Every stored relationship comes out with the same direction, kind and references.
function assertMeaningKept(input, layout) {
  assert.equal(layout.edges.length, input.edges.length);
  const byId = new Map(layout.edges.map((e) => [e.edge_id, e]));
  for (const e of input.edges) {
    const out = byId.get(e.edge_id);
    assert.ok(out, 'edge kept: ' + e.edge_id);
    assert.equal(out.from_node, e.from_node);
    assert.equal(out.to_node, e.to_node);
    assert.equal(out.evidence_kind, e.evidence_kind);
    assert.deepEqual(out.event_ids, e.event_ids);
    assert.equal(out.reason_id, e.reason_id);
  }
  assert.deepEqual(layout.nodes.map((n) => n.node_id), input.nodes.map((n) => n.node_id));
  assert.deepEqual(layout.nodes.map((n) => n.number), input.nodes.map((_, i) => i + 1));
}

const insideCanvas = ({ size, nodes }) => nodes.every((n) => n.x - 28 >= 0 && n.x + 28 <= size && n.y - 28 >= 0 && n.y + 28 <= size);

test('small graphs (1 and 3 nodes) are drawn with meaning kept', () => {
  for (const [n, e] of [[1, 0], [3, 2]]) {
    const input = graph(n, e);
    const layout = layoutAttackPath(input);
    assert.equal(layout.status, 'available');
    assertMeaningKept(input, layout);
    assert.ok(insideCanvas(layout));
  }
});

test('24 nodes: seat reordering applies, meaning and numbering unchanged', () => {
  const input = graph(24, 48);
  const layout = layoutAttackPath(input);
  assert.equal(layout.status, 'available');
  assertMeaningKept(input, layout);
  assert.ok(insideCanvas(layout));
});

test('25 nodes: above the reorder limit, nodes keep plain stored-ID order around the circle', () => {
  const input = graph(25, 50);
  const layout = layoutAttackPath(input);
  assert.equal(layout.status, 'available');
  assertMeaningKept(input, layout);
  const c = layout.size / 2;
  const angles = layout.nodes.map((nd) => Math.atan2(nd.y - c, nd.x - c));
  const expected = layout.nodes.map((_, i) => Math.atan2(Math.sin(-Math.PI / 2 + i * 2 * Math.PI / 25), Math.cos(-Math.PI / 2 + i * 2 * Math.PI / 25)));
  angles.forEach((a, i) => assert.ok(Math.abs(a - expected[i]) < 1e-9, 'node ' + (i + 1) + ' in ID order'));
});

test('exactly at the limit (60 nodes / 120 edges) is still drawn', () => {
  assert.equal(MAX_GRAPH_NODES, 60);
  assert.equal(MAX_GRAPH_EDGES, 120);
  const input = graph(60, 120);
  const layout = layoutAttackPath(input);
  assert.equal(layout.status, 'available');
  assertMeaningKept(input, layout);
  assert.ok(insideCanvas(layout));
});

test('over the limit falls back to the list (61 nodes or 121 edges)', () => {
  assert.equal(layoutAttackPath(graph(61, 10)).status, 'too-large');
  assert.equal(layoutAttackPath(graph(60, 121)).status, 'too-large');
});

test('layout does not mutate the stored graph', () => {
  const input = graph(24, 48);
  const before = JSON.stringify(input);
  layoutAttackPath(input);
  assert.equal(JSON.stringify(input), before);
});
