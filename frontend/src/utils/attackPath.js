import { normalizeEvidenceKind } from './evidenceKind.js';

// Attack Path display data (GET /incidents/{id}/attack-path).
// Only relationships provided by the API are drawn; nothing is added here.

const isId = (value) => typeof value === 'string' && value !== '';

export function buildAttackPathView(path, incident) {
  const empty = { nodes: [], edges: [], columns: 0, rows: 0 };
  if (!path || typeof path !== 'object' || Array.isArray(path)) {
    return { status: 'unavailable', ...empty };
  }
  if (incident && path.incident_id !== incident.incident_id) {
    return { status: 'mismatch', ...empty };
  }

  // Nodes: first occurrence of each node_id wins.
  const nodeById = new Map();
  for (const n of Array.isArray(path.nodes) ? path.nodes : []) {
    if (n && isId(n.node_id) && !nodeById.has(n.node_id)) nodeById.set(n.node_id, n);
  }

  const reasonById = new Map();
  for (const r of Array.isArray(incident?.correlation_reasons) ? incident.correlation_reasons : []) {
    if (r && isId(r.reason_id)) reasonById.set(r.reason_id, r);
  }

  const edges = (Array.isArray(path.edges) ? path.edges : [])
    .filter((e) => e && isId(e.edge_id))
    .map((e) => {
      const kind = normalizeEvidenceKind(e.evidence_kind);
      const reasonId = isId(e.reason_id) ? e.reason_id : null;
      const reason = reasonId ? reasonById.get(reasonId) ?? null : null;
      return {
        id: e.edge_id,
        from: e.from_node,
        to: e.to_node,
        relation: isId(e.relation) ? e.relation : null,
        kind,
        eventIds: Array.isArray(e.event_ids) ? e.event_ids.filter(isId) : [],
        reasonId,
        reason,
        missingNode: !nodeById.has(e.from_node) || !nodeById.has(e.to_node),
        inferredWithoutReason: kind === 'inferred' && reasonId === null,
        reasonNotFound: reasonId !== null && reason === null,
      };
    });

  // Layered layout: a node sits one column right of its furthest source.
  // Capped iterations keep cycles from looping forever.
  const level = new Map([...nodeById.keys()].map((id) => [id, 0]));
  const drawable = edges.filter((e) => !e.missingNode && e.from !== e.to);
  for (let pass = 0; pass < nodeById.size; pass += 1) {
    let changed = false;
    for (const e of drawable) {
      const next = Math.min(level.get(e.from) + 1, nodeById.size - 1);
      if (level.get(e.to) < next) {
        level.set(e.to, next);
        changed = true;
      }
    }
    if (!changed) break;
  }

  const rowsUsed = new Map();
  const nodes = [...nodeById.values()].map((n) => {
    const col = level.get(n.node_id);
    const row = rowsUsed.get(col) ?? 0;
    rowsUsed.set(col, row + 1);
    return {
      id: n.node_id,
      type: isId(n.entity_type) ? n.entity_type : null,
      label: typeof n.label === 'string' && n.label !== '' ? n.label : null,
      col,
      row,
    };
  });

  return {
    status: nodes.length > 0 ? 'ok' : 'empty',
    nodes,
    edges,
    columns: nodes.length ? Math.max(...nodes.map((n) => n.col)) + 1 : 0,
    rows: nodes.length ? Math.max(...rowsUsed.values()) : 0,
  };
}
