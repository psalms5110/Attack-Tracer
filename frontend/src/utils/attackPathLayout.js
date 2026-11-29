// Presentation only: the existing API adapter validates references.
// Never infer temporal stages, add edges, or render raw labels.
export const MAX_GRAPH_NODES = 60;
export const MAX_GRAPH_EDGES = 120;
const NODE_RADIUS = 28;
const compareId = (a, b) => a < b ? -1 : a > b ? 1 : 0;
const point = (x, y) => ({ x, y });
const toward = (a, b, distance) => {
  const length = Math.hypot(b.x - a.x, b.y - a.y);
  return point(a.x + (b.x - a.x) * distance / length,
    a.y + (b.y - a.y) * distance / length);
};

export function layoutAttackPath(graph) {
  if (graph.nodes.length > MAX_GRAPH_NODES || graph.edges.length > MAX_GRAPH_EDGES)
    return { status: 'too-large' };
  if (!graph.nodes.length) return { status: 'empty' };
  const sorted = [...graph.nodes].sort((a, b) => compareId(a.node_id, b.node_id));
  const radius = Math.max(145, sorted.length * 24);
  const size = 2 * radius + 200;
  const center = size / 2;
  const nodes = sorted.map((node, i) => {
    const angle = -Math.PI / 2 + i * 2 * Math.PI / sorted.length;
    return { node_id: node.node_id, entity_type: node.entity_type, number: i + 1,
      x: sorted.length === 1 ? center : center + radius * Math.cos(angle),
      y: sorted.length === 1 ? center : center + radius * Math.sin(angle) };
  });
  const byId = new Map(nodes.map(n => [n.node_id, n]));
  const edges = [...graph.edges].sort((a, b) => compareId(a.edge_id, b.edge_id));
  const groups = new Map();
  for (const e of edges) {
    const key = JSON.stringify([e.from_node, e.to_node].sort(compareId));
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(e);
  }
  const positions = new Map();
  for (const group of groups.values()) {
    group.forEach((edge, i) => positions.set(edge.edge_id, { i, count: group.length }));
  }
  const links = edges.map((edge, index) => {
    const a = byId.get(edge.from_node), b = byId.get(edge.to_node);
    if (!a || !b) throw new Error('Unknown graph endpoint');
    const { i, count } = positions.get(edge.edge_id);
    let d;
    if (a === b) {
      // Distinct loops fan around the vertex without extending the canvas
      // for every parallel edge. Selection remains available by dropdown.
      const angle = i * 2 * Math.PI / count;
      const at = (theta, r) => point(a.x + Math.cos(theta) * r, a.y + Math.sin(theta) * r);
      const start = at(angle - 0.55, NODE_RADIUS), end = at(angle + 0.55, NODE_RADIUS + 3);
      const c1 = at(angle - 0.9, 84), c2 = at(angle + 0.9, 84);
      d = 'M ' + start.x + ' ' + start.y + ' C ' + c1.x + ' ' + c1.y + ' '
        + c2.x + ' ' + c2.y + ' ' + end.x + ' ' + end.y;
    } else {
      // Bound curvature and separate reverse/parallel directions using a
      // canonical unordered pair, irrespective of the directed edge.
      const left = compareId(a.node_id, b.node_id) < 0 ? a : b;
      const right = left === a ? b : a;
      const dx = right.x - left.x, dy = right.y - left.y;
      const length = Math.hypot(dx, dy);
      const offset = count === 1 ? 0 : 100 * (i / (count - 1) - 0.5);
      const c = point((a.x + b.x) / 2 - dy * offset / length,
        (a.y + b.y) / 2 + dx * offset / length);
      const start = toward(a, c, NODE_RADIUS), end = toward(b, c, NODE_RADIUS + 3);
      d = 'M ' + start.x + ' ' + start.y + ' Q ' + c.x + ' ' + c.y + ' ' + end.x + ' ' + end.y;
    }
    return { edge_id: edge.edge_id, from_node: edge.from_node, to_node: edge.to_node,
      from_number: a.number, to_number: b.number, number: index + 1,
      evidence_kind: edge.evidence_kind, event_ids: [...edge.event_ids],
      reason_id: edge.reason_id, ...(edge.relation_label ? { relation_label: edge.relation_label } : {}), d };
  });
  return { status: 'available', size, nodes, edges: links };
}
