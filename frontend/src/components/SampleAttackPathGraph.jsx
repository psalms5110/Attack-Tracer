import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import EmptyState from './EmptyState';
import ErrorState from './ErrorState';
import EvidenceKindBadge from './EvidenceKindBadge';
import { formatLabel } from '../utils/formatLabel';
import { maskSensitive } from '../utils/maskSensitive';
import { buildAttackPathView } from '../utils/attackPath';

// Reconstructed Attack Path graph (요청서 2.4). Draws only the nodes and edges
// the response contains, in their stored direction. Observed = solid green,
// Inferred = dashed violet, Unknown = dotted gray. Arrows show the stored
// relationship direction, not confirmed causation or attack success.
// Nodes without an approved label get a display alias such as "Host 1";
// IDs are never parsed to invent IPs or host names.

const NODE_W = 170;
const NODE_H = 52;
const COL_GAP = 110;
const ROW_GAP = 36;
const PAD = 24;

const EDGE_STYLE = {
  observed: { stroke: '#34d399', dash: undefined, marker: 'arrow-observed' },
  inferred: { stroke: '#a78bfa', dash: '6 5', marker: 'arrow-inferred' },
};
const UNKNOWN_EDGE = { stroke: '#64748b', dash: '2 4', marker: 'arrow-unknown' };

const TYPE_TAG = {
  ip: 'IP', host: 'HOST', user: 'USER', process: 'PROC', service: 'SVC',
  activity: 'ACT', file: 'FILE', domain: 'DOMAIN', network: 'NET',
};
const tagFor = (type) => (type ? TYPE_TAG[type] ?? type.toUpperCase().slice(0, 6) : '?');
const truncate = (text, max) => (text.length > max ? `${text.slice(0, max - 1)}…` : text);

const nodeX = (n) => PAD + n.col * (NODE_W + COL_GAP);
const nodeY = (n) => PAD + n.row * (NODE_H + ROW_GAP);

// Connect facing sides: right→left forward, left→right backward,
// bottom→top (or top→bottom) inside one column.
function edgePoints(a, b) {
  const midY = (n) => nodeY(n) + NODE_H / 2;
  const midX = (n) => nodeX(n) + NODE_W / 2;
  if (b.col > a.col) return [nodeX(a) + NODE_W, midY(a), nodeX(b), midY(b)];
  if (b.col < a.col) return [nodeX(a), midY(a), nodeX(b) + NODE_W, midY(b)];
  return b.row > a.row
    ? [midX(a), nodeY(a) + NODE_H, midX(b), nodeY(b)]
    : [midX(a), nodeY(a), midX(b), nodeY(b) + NODE_H];
}

// "Host 1", "Activity 2" … numbered per entity type in response order.
function withDisplayNames(nodes) {
  const counters = new Map();
  return nodes.map((n) => {
    if (n.label) return { ...n, display: maskSensitive(n.label) };
    const type = n.type ?? 'entity';
    const next = (counters.get(type) ?? 0) + 1;
    counters.set(type, next);
    return { ...n, display: `${formatLabel(type) ?? 'Entity'} ${next}` };
  });
}

function EventChips({ ids, eventLink }) {
  if (ids.length === 0) return <p className="italic text-slate-500">No events linked.</p>;
  return (
    <div className="flex flex-wrap gap-2">
      {ids.map((id) => {
        const path = eventLink ? eventLink(id) : null;
        return path ? (
          <Link key={id} to={path} className="rounded border border-white/10 bg-white/5 px-2 py-0.5 font-mono text-[11px] text-slate-300 hover:text-white">
            ↳ {id}
          </Link>
        ) : (
          <span key={id} className="rounded border border-dashed border-white/10 px-2 py-0.5 font-mono text-[11px] text-slate-500">
            ↳ {id}
          </span>
        );
      })}
    </div>
  );
}

const relationText = (edge) => (edge.relation ? formatLabel(edge.relation) : 'Stored relationship');

function EdgeDetail({ edge, nodesById, eventLink }) {
  const from = nodesById.get(edge.from);
  const to = nodesById.get(edge.to);
  return (
    <div className="space-y-3 text-xs">
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-slate-300">{from?.display ?? 'Unknown node'}</span>
        <span className="text-slate-500">→ {relationText(edge)} →</span>
        <span className="text-slate-300">{to?.display ?? 'Unknown node'}</span>
        <EvidenceKindBadge kind={edge.kind} />
      </div>

      <div>
        <div className="mb-1 text-slate-500">Correlation Reason</div>
        {edge.reason ? (
          <p className="text-slate-200">
            <span className="mr-2 font-mono text-slate-400">#{edge.reasonId}</span>
            {edge.reason.description
              ? maskSensitive(edge.reason.description)
              : <span className="italic text-slate-500">Description is not displayed until the display contract is agreed.</span>}
          </p>
        ) : edge.reasonId ? (
          <p className="text-amber-300/80">
            Reason #{edge.reasonId} is not included in this incident&apos;s correlation reasons.
          </p>
        ) : (
          <p className="italic text-slate-500">
            {edge.kind === 'observed' ? 'Not needed for an observed relationship.' : 'No reason linked.'}
          </p>
        )}
      </div>

      {edge.inferredWithoutReason && (
        <p className="text-amber-300/80">Inferred relationship without a linked correlation reason. Treat as unconfirmed.</p>
      )}
      {edge.kind === null && (
        <p className="text-amber-300/80">Evidence kind is missing or unknown. Treat as unconfirmed.</p>
      )}

      <div>
        <div className="mb-1 text-slate-500">Events</div>
        <EventChips ids={edge.eventIds} eventLink={eventLink} />
      </div>
    </div>
  );
}

// Nodes have no event list of their own; use the edges actually connected to them.
function NodeDetail({ node, edges, nodesById, eventLink, onSelectEdge }) {
  const connected = edges.filter((e) => e.from === node.id || e.to === node.id);
  const eventIds = [...new Set(connected.flatMap((e) => e.eventIds))];
  return (
    <div className="space-y-3 text-xs">
      <div className="flex items-center gap-2">
        <span className="rounded border border-white/10 bg-white/5 px-1.5 py-0.5 text-[10px] font-semibold text-sky-300">{tagFor(node.type)}</span>
        <span className="text-slate-200">{node.display}</span>
      </div>
      <div>
        <div className="mb-1 text-slate-500">Connected relationships ({connected.length})</div>
        {connected.length === 0 ? (
          <p className="italic text-slate-500">No relationships.</p>
        ) : (
          <ul className="space-y-1">
            {connected.map((e) => (
              <li key={e.id}>
                <button type="button" onClick={() => onSelectEdge(e.id)} className="flex flex-wrap items-center gap-2 text-left text-slate-300 hover:text-white">
                  <span>{nodesById.get(e.from)?.display ?? 'Unknown node'} → {nodesById.get(e.to)?.display ?? 'Unknown node'}</span>
                  <EvidenceKindBadge kind={e.kind} />
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
      <div>
        <div className="mb-1 text-slate-500">Events referenced by these relationships</div>
        <EventChips ids={eventIds} eventLink={eventLink} />
      </div>
    </div>
  );
}

export default function SampleAttackPathGraph({ path, incident, eventLink }) {
  const [selected, setSelected] = useState(null); // { kind: 'edge' | 'node', id }
  const view = buildAttackPathView(path, incident);

  if (view.status === 'unavailable') return <EmptyState message="No attack path found." />;
  if (view.status === 'empty') return <EmptyState message="No relationships found." />;
  if (view.status === 'mismatch') {
    return <ErrorState message="Attack path does not match this incident. Nothing is shown." />;
  }

  const nodes = withDisplayNames(view.nodes);
  const nodesById = new Map(nodes.map((n) => [n.id, n]));
  const width = PAD * 2 + view.columns * NODE_W + (view.columns - 1) * COL_GAP;
  const height = PAD * 2 + view.rows * NODE_H + (view.rows - 1) * ROW_GAP;
  const drawable = view.edges.filter((e) => !e.missingNode && e.from !== e.to);
  const dangling = view.edges.filter((e) => e.missingNode);
  const selectedEdge = selected?.kind === 'edge' ? view.edges.find((e) => e.id === selected.id) : null;
  const selectedNode = selected?.kind === 'node' ? nodesById.get(selected.id) : null;
  const pick = (kind, id) => () => setSelected({ kind, id });
  const onKey = (fn) => (ev) => {
    if (ev.key === 'Enter' || ev.key === ' ') {
      ev.preventDefault();
      fn();
    }
  };

  return (
    <div className="space-y-4" data-testid="attack-path-graph">
      <div className="flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-slate-400">
        <span className="flex items-center gap-2"><EvidenceKindBadge kind="observed" /> Present in logs (solid)</span>
        <span className="flex items-center gap-2"><EvidenceKindBadge kind="inferred" /> Reconstructed by correlation (dashed)</span>
      </div>
      <p className="text-[11px] text-slate-500">
        Arrows show the stored relationship direction, not confirmed cause and effect or attack success.
        Select a node or a line to see its evidence.
      </p>

      <div className="overflow-x-auto rounded-lg border border-white/10 bg-black/20">
        <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Reconstructed attack path graph">
          <defs>
            {[['arrow-observed', '#34d399'], ['arrow-inferred', '#a78bfa'], ['arrow-unknown', '#64748b']].map(([id, color]) => (
              <marker key={id} id={id} viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
                <path d="M0,0 L10,5 L0,10 z" fill={color} />
              </marker>
            ))}
          </defs>

          {drawable.map((e) => {
            const [x1, y1, x2, y2] = edgePoints(nodesById.get(e.from), nodesById.get(e.to));
            const style = EDGE_STYLE[e.kind] ?? UNKNOWN_EDGE;
            const active = selectedEdge?.id === e.id
              || (selectedNode && (e.from === selectedNode.id || e.to === selectedNode.id));
            const select = pick('edge', e.id);
            return (
              <g key={e.id} role="button" tabIndex={0} aria-label={`${relationText(e)}, ${e.kind ?? 'unknown'} relationship`}
                onClick={select} onKeyDown={onKey(select)} className="cursor-pointer outline-none">
                <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="transparent" strokeWidth="14" />
                <line x1={x1} y1={y1} x2={x2} y2={y2} stroke={style.stroke} strokeWidth={active ? 3 : 1.8}
                  strokeDasharray={style.dash} markerEnd={`url(#${style.marker})`} opacity={selected && !active ? 0.45 : 1} />
                {e.relation && (
                  <text x={(x1 + x2) / 2} y={(y1 + y2) / 2 - 8} textAnchor="middle" fontSize="11" fill={active ? '#ffffff' : '#94a3b8'}>
                    {truncate(relationText(e), 22)}
                  </text>
                )}
              </g>
            );
          })}

          {nodes.map((n) => {
            const active = selectedNode?.id === n.id;
            const select = pick('node', n.id);
            return (
              <g key={n.id} transform={`translate(${nodeX(n)}, ${nodeY(n)})`} role="button" tabIndex={0}
                aria-label={`${n.display}, ${n.type ?? 'unknown'} node`} onClick={select} onKeyDown={onKey(select)}
                className="cursor-pointer outline-none">
                <rect width={NODE_W} height={NODE_H} rx="10" fill="rgba(15,23,42,0.9)"
                  stroke={active ? '#93c5fd' : 'rgba(255,255,255,0.15)'} strokeWidth={active ? 2 : 1} />
                <text x="12" y="20" fontSize="10" fontWeight="600" fill="#93c5fd">{tagFor(n.type)}</text>
                <text x="12" y="38" fontSize="12" fill="#e2e8f0">{truncate(n.display, 22)}</text>
                <title>{n.display}</title>
              </g>
            );
          })}
        </svg>
      </div>

      {dangling.length > 0 && (
        <p className="text-xs text-amber-300/80">
          {dangling.length} relationship(s) reference a node that is not in this path and are not drawn.
        </p>
      )}

      <div className="rounded-lg border border-white/10 bg-black/20 p-4">
        <h4 className="mb-3 text-sm font-semibold text-white">Selection</h4>
        {selectedEdge ? (
          <EdgeDetail edge={selectedEdge} nodesById={nodesById} eventLink={eventLink} />
        ) : selectedNode ? (
          <NodeDetail node={selectedNode} edges={view.edges} nodesById={nodesById} eventLink={eventLink} onSelectEdge={(id) => setSelected({ kind: 'edge', id })} />
        ) : (
          <p className="text-xs text-slate-500">Select a node or a relationship line.</p>
        )}
      </div>
    </div>
  );
}
