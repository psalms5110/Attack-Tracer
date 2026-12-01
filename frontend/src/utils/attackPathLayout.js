// Presentation only: the existing API adapter validates references.
// Never infer temporal stages, add edges, or render raw labels.
export const MAX_GRAPH_NODES = 60;
export const MAX_GRAPH_EDGES = 120;
// Above this size the seat search is skipped and the plain ID order is kept,
// so large graphs stay fast. Numbering never depends on this.
const MAX_REORDER_NODES = 24;
const NODE_RADIUS = 28;
const compareId = (a, b) => a < b ? -1 : a > b ? 1 : 0;
const point = (x, y) => ({ x, y });
const toward = (a, b, distance) => {
  const length = Math.hypot(b.x - a.x, b.y - a.y);
  return point(a.x + (b.x - a.x) * distance / length,
    a.y + (b.y - a.y) * distance / length);
};

// Two straight chords of a circle cross exactly when one endpoint of the
// second lies strictly inside the arc of the first and the other outside.
const between = (x, a, b) => (a < b ? a < x && x < b : x > a || x < b);
function countCrossings(chords, seatOf) {
  let total = 0;
  for (let i = 0; i < chords.length; i++) {
    const a = seatOf[chords[i][0]], b = seatOf[chords[i][1]];
    for (let j = i + 1; j < chords.length; j++) {
      const c = seatOf[chords[j][0]], d = seatOf[chords[j][1]];
      if (a === c || a === d || b === c || b === d) continue;
      if (between(c, a, b) !== between(d, a, b)) total++;
    }
  }
  return total;
}

// Chooses where each entity sits on the circle so fewer relationship lines
// cross. Deterministic: starts from ID order and only accepts strict
// improvements, scanning pairs in a fixed order. Only positions change; the
// entity numbers stay in stored ID order.
export function circleSeats(count, chords) {
  const seatOf = Array.from({ length: count }, (_, i) => i);
  if (count < 4 || count > MAX_REORDER_NODES || chords.length < 2) return seatOf;
  let best = countCrossings(chords, seatOf);
  for (let pass = 0; pass < 8 && best > 0; pass++) {
    let improved = false;
    for (let i = 0; i < count; i++) {
      for (let j = i + 1; j < count; j++) {
        [seatOf[i], seatOf[j]] = [seatOf[j], seatOf[i]];
        const next = countCrossings(chords, seatOf);
        if (next < best) {
          best = next;
          improved = true;
        } else {
          [seatOf[i], seatOf[j]] = [seatOf[j], seatOf[i]];
        }
      }
    }
    if (!improved) break;
  }
  return seatOf;
}

export function layoutAttackPath(graph) {
  if (graph.nodes.length > MAX_GRAPH_NODES || graph.edges.length > MAX_GRAPH_EDGES)
    return { status: 'too-large' };
  if (!graph.nodes.length) return { status: 'empty' };
  const sorted = [...graph.nodes].sort((a, b) => compareId(a.node_id, b.node_id));
  const radius = Math.max(145, sorted.length * 24);
  const size = 2 * radius + 200;
  const center = size / 2;
  const indexOf = new Map(sorted.map((n, i) => [n.node_id, i]));
  // Each unordered pair counts once; self-loops never cross anything.
  const pairs = new Map();
  for (const e of graph.edges) {
    const a = indexOf.get(e.from_node), b = indexOf.get(e.to_node);
    if (a === undefined || b === undefined || a === b) continue;
    pairs.set(Math.min(a, b) + ':' + Math.max(a, b), [a, b]);
  }
  const seatOf = circleSeats(sorted.length, [...pairs.values()]);
  const nodes = sorted.map((node, i) => {
    const angle = -Math.PI / 2 + seatOf[i] * 2 * Math.PI / sorted.length;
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
