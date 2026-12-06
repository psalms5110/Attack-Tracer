import test from 'node:test';
import assert from 'node:assert/strict';
import { layoutAttackPath, MAX_GRAPH_NODES, MAX_GRAPH_EDGES } from './attackPathLayout.js';

const nodes = ['b','a','c','isolated'].map(node_id => ({node_id,entity_type:'activity',label:'PRIVATE-NODE'}));
const edges = [
  ['z','a','b','observed'], ['y','b','a','inferred'], ['x','a','b','inferred'],
  ['w','a','a','observed'], ['v','a','a','inferred'], ['u','b','c','observed'], ['t','c','a','observed'],
].map(([edge_id,from_node,to_node,evidence_kind]) => ({
  edge_id,from_node,to_node,evidence_kind,event_ids:['evt'],reason_id:evidence_kind==='inferred'?'reason':null,
  relation:'PRIVATE-RELATION',
}));
const graph = {nodes,edges};

test('deterministic geometry preserves exact vertices, directed edges and evidence without raw labels', () => {
  const before = structuredClone(graph);
  const layout = layoutAttackPath(graph);
  assert.deepEqual(layout,layoutAttackPath({nodes:[...nodes].reverse(),edges:[...edges].reverse()}));
  assert.deepEqual(graph,before);
  assert.equal(layout.status,'available');
  assert.equal(layout.nodes.length,nodes.length);
  assert.equal(layout.edges.length,edges.length);
  for (const edge of edges) {
    const row=layout.edges.find(e=>e.edge_id===edge.edge_id);
    for (const key of ['from_node','to_node','evidence_kind','event_ids','reason_id'])
      assert.deepEqual(row[key],edge[key]);
    assert.ok(!/NaN|Infinity/.test(row.d));
  }
  assert.equal(new Set(layout.edges.map(e=>e.d)).size,edges.length);
  assert.ok(!JSON.stringify(layout).includes('PRIVATE-'));
});

test('empty, isolated, self loop and oversized graph handling', () => {
  assert.deepEqual(layoutAttackPath({nodes:[],edges:[]}),{status:'empty'});
  const one=layoutAttackPath({nodes:[nodes[0]],edges:[]});
  assert.equal(one.nodes.length,1);
  assert.equal(one.edges.length,0);
  const loop=layoutAttackPath({nodes:[nodes[0]],edges:[{...edges[0],from_node:'b',to_node:'b'}]});
  assert.match(loop.edges[0].d,/ C /);
  assert.ok(!/NaN|Infinity/.test(loop.edges[0].d));
  assert.deepEqual(layoutAttackPath({nodes:Array(MAX_GRAPH_NODES+1).fill(nodes[0]),edges:[]}),{status:'too-large'});
  assert.deepEqual(layoutAttackPath({nodes,edges:Array(MAX_GRAPH_EDGES+1).fill(edges[0])}),{status:'too-large'});
  assert.throws(()=>layoutAttackPath({nodes,edges:[{...edges[0],to_node:'unknown'}]}),/Unknown graph endpoint/);
});

test('exact reorder boundary and render limit preserve all directed references', () => {
  for (const [count, edgeCount] of [[24, 30], [25, 30], [60, 120]]) {
    const ns = Array.from({length: count}, (_, i) => ({
      node_id: 'node-' + String(i).padStart(3, '0'), entity_type: 'activity',
      label: 'PRIVATE-NODE',
    }));
    const es = Array.from({length: edgeCount}, (_, i) => ({
      edge_id: 'edge-' + String(i).padStart(3, '0'),
      from_node: ns[i % count].node_id, to_node: ns[(i + 1 + Math.floor(i / count)) % count].node_id,
      evidence_kind: i % 2 ? 'inferred' : 'observed',
      reason_id: i % 2 ? 'reason' : null, event_ids: ['evt'], relation: 'PRIVATE-RELATION',
    }));
    const layout = layoutAttackPath({nodes: ns, edges: es});
    assert.equal(layout.status, 'available');
    assert.equal(layout.nodes.length, count);
    assert.equal(layout.edges.length, edgeCount);
    assert.deepEqual(layout, layoutAttackPath({nodes: [...ns].reverse(), edges: [...es].reverse()}));
    for (const [i, edge] of layout.edges.entries()) {
      for (const key of ['edge_id','from_node','to_node','evidence_kind','event_ids','reason_id'])
        assert.deepEqual(edge[key], es[i][key]);
      assert.ok(!/NaN|Infinity/.test(edge.d));
    }
    assert.ok(!JSON.stringify(layout).includes('PRIVATE-'));
    if (count === 60) {
      assert.deepEqual(layoutAttackPath({nodes: [...ns, {node_id:'extra',entity_type:'activity'}], edges:es}), {status:'too-large'});
      assert.deepEqual(layoutAttackPath({nodes:ns, edges:[...es, {...es[0],edge_id:'extra'}]}), {status:'too-large'});
    }
  }
});
