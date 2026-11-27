import React from 'react';
import EntityLabel from './EntityLabel';
import EvidenceKindBadge from './EvidenceKindBadge';
import EmptyState from './EmptyState';
import { formatLabel } from '../utils/formatLabel';
import { normalizeEvidenceKind } from '../utils/evidenceKind';

// Line style per evidence_kind. Unknown kinds stay neutral gray and are never
// drawn like an observed relationship (ui-naming.md 6장).
const LINE = {
  observed: { line: 'border-solid border-emerald-400/60', arrow: 'text-emerald-300' },
  inferred: { line: 'border-dashed border-violet-400/60', arrow: 'text-violet-300' },
};
const UNKNOWN_LINE = { line: 'border-dotted border-slate-500/60', arrow: 'text-slate-500' };

function NodeLabel({ node }) {
  if (!node) return <span className="text-xs italic text-slate-500">Unknown node</span>;
  return <EntityLabel type={node.entity_type} value={node.label} />;
}

function Legend() {
  return (
    <div className="mb-4 flex flex-wrap items-center gap-x-6 gap-y-2 text-xs text-slate-400">
      <span className="flex items-center gap-2">
        <EvidenceKindBadge kind="observed" /> Present in logs
      </span>
      <span className="flex items-center gap-2">
        <EvidenceKindBadge kind="inferred" /> Reconstructed by correlation
      </span>
    </div>
  );
}

export default function RelationshipList({ nodes = [], edges = [] }) {
  const nodeMap = Object.fromEntries(nodes.map((n) => [n.node_id, n]));

  if (edges.length === 0) {
    return <EmptyState message="No relationships found." />;
  }

  return (
    <div>
      <Legend />
      <ul className="space-y-2.5">
        {edges.map((e) => {
          const kind = normalizeEvidenceKind(e.evidence_kind);
          const style = LINE[kind] ?? UNKNOWN_LINE;
          const eventCount = (e.event_ids ?? []).length;

          return (
            <li key={e.edge_id} className="rounded-lg border border-white/10 bg-black/20 p-3">
              <div className="flex flex-wrap items-center gap-3">
                <NodeLabel node={nodeMap[e.from_node]} />

                <span className="flex items-center gap-2 text-xs text-slate-400">
                  <span className={`h-px w-8 border-t ${style.line}`} />
                  <span>{formatLabel(e.relation) ?? 'Unknown relation'}</span>
                  <span className={style.arrow}>▶</span>
                </span>

                <NodeLabel node={nodeMap[e.to_node]} />

                <span className="ml-auto flex items-center gap-3">
                  <span className="text-xs text-slate-500">
                    {eventCount} {eventCount === 1 ? 'event' : 'events'}
                  </span>
                  <EvidenceKindBadge kind={e.evidence_kind} />
                </span>
              </div>

              {kind === 'inferred' && !e.reason_id && (
                <p className="mt-2 text-xs text-amber-300/80">
                  Inferred relationship without a linked correlation reason. Treat as unconfirmed.
                </p>
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );
}
