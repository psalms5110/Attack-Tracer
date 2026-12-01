import React, { useId, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { layoutAttackPath } from '../utils/attackPathLayout.js';

const colors = { observed: '#6ee7b7', inferred: '#c4b5fd' };
const ZOOM = [0.5, 0.75, 1, 1.25, 1.5, 2];
// 100% fits the whole graph inside the box (width and FIT_HEIGHT), so it opens
// without scrollbars on the dashboard preview and the detail page alike.
// Zooming in grows past the box and the frame scrolls.
const FIT_HEIGHT_REM = 33;
const activate = (event, fn) => {
  if (event.key === 'Enter' || event.key === ' ') {
    event.preventDefault();
    fn();
  }
};

export default function AttackPathGraph({ graph, eventLink }) {
  const prefix = useId();
  const layout = useMemo(() => layoutAttackPath(graph), [graph]);
  const [zoom, setZoom] = useState(2);
  const [selection, setSelection] = useState(null);
  if (layout.status !== 'available') {
    return (
      <p data-testid="attack-graph-unavailable" className="text-xs text-slate-400">
        {layout.status === 'too-large'
          ? 'Graph preview limit exceeded (60 entities / 120 relationships). All stored relationships remain in the list below.'
          : 'No stored entities to visualize.'}
      </p>
    );
  }
  const selectedNode = selection?.kind === 'node' ? layout.nodes.find(n => n.number === selection.number) : null;
  const selectedEdge = selection?.kind === 'edge' ? layout.edges.find(e => e.number === selection.number) : null;
  const select = (kind, number) => setSelection({ kind, number });
  const marker = kind => prefix + '-' + kind;
  const scale = ZOOM[zoom];
  return (
    <section data-testid="local-attack-path-graph" className="space-y-3 rounded-xl border border-white/10 bg-black/20 p-3">
      <h3 className="text-sm font-semibold text-slate-100">Stored relationship graph</h3>
      <p className="text-xs text-slate-400">
        Layout is not a timeline or proof of causality. Numbered entities correspond to stored references.
      </p>
      <div className="flex flex-wrap items-center gap-2 text-xs text-slate-300">
        <button type="button" aria-label="Zoom out" disabled={zoom === 0}
          onClick={() => setZoom(z => Math.max(0, z - 1))} className="rounded border border-white/20 px-3 py-1 disabled:opacity-40">−</button>
        <output aria-label="Graph zoom">{Math.round(scale * 100)}%</output>
        <button type="button" aria-label="Zoom in" disabled={zoom === ZOOM.length - 1}
          onClick={() => setZoom(z => Math.min(ZOOM.length - 1, z + 1))} className="rounded border border-white/20 px-3 py-1 disabled:opacity-40">+</button>
        <button type="button" onClick={() => { setZoom(2); setSelection(null); }}
          className="rounded border border-white/20 px-3 py-1">Reset graph</button>
        <span className="text-emerald-300">Solid: Observed</span>
        <span className="text-violet-300">Dashed: Inferred</span>
      </div>
      <div tabIndex={0} role="region" aria-label="Scrollable relationship graph"
        className="max-h-[34rem] overflow-auto rounded-lg border border-white/10 bg-slate-950/60 [color-scheme:dark]">
        {/* Sized relative to the box, not in fixed pixels: the viewBox keeps the
            aspect ratio and centres the drawing, so nothing is cut at 100%. */}
        <svg role="group" aria-label="Directed stored relationships"
          viewBox={'0 0 ' + layout.size + ' ' + layout.size}
          style={{ width: scale * 100 + '%', height: FIT_HEIGHT_REM * scale + 'rem' }}
          className="mx-auto block max-w-none shrink-0">
          <defs>
            {Object.entries(colors).map(([kind, color]) => (
              <marker key={kind} id={marker(kind)} viewBox="0 0 10 10" refX="9" refY="5"
                markerWidth="7" markerHeight="7" orient="auto">
                <path d="M0 0 L10 5 L0 10 Z" fill={color}/>
              </marker>
            ))}
          </defs>
          {layout.edges.map(e => (
            <g key={e.edge_id} role="button" tabIndex={0}
              aria-label={'Relationship ' + e.number + ': entity ' + e.from_number + ' to ' + e.to_number + ', ' + e.evidence_kind}
              aria-pressed={selectedEdge?.number === e.number}
              data-testid="graph-edge" data-edge-id={e.edge_id} data-from={e.from_node}
              data-to={e.to_node} data-kind={e.evidence_kind}
              className="cursor-pointer focus:outline focus:outline-2 focus:outline-sky-300"
              onClick={() => select('edge', e.number)} onKeyDown={event => activate(event, () => select('edge', e.number))}>
              <path d={e.d} fill="none" stroke="transparent" strokeWidth="14"/>
              <path d={e.d} fill="none" stroke={colors[e.evidence_kind]}
                strokeWidth={selectedEdge?.number === e.number ? 4 : 2}
                strokeDasharray={e.evidence_kind === 'inferred' ? '6 4' : undefined}
                markerEnd={'url(#' + marker(e.evidence_kind) + ')'}/>
            </g>
          ))}
          {layout.nodes.map(n => (
            <g key={n.node_id} role="button" tabIndex={0} aria-label={'Entity ' + n.number + ', ' + n.entity_type}
              aria-pressed={selectedNode?.number === n.number}
              data-testid="graph-node" data-node-id={n.node_id}
              className="cursor-pointer focus:outline focus:outline-2 focus:outline-sky-300"
              onClick={() => select('node', n.number)} onKeyDown={event => activate(event, () => select('node', n.number))}>
              <circle cx={n.x} cy={n.y} r="28" fill="#17263c"
                stroke={selectedNode?.number === n.number ? '#7dd3fc' : '#94a3b8'}
                strokeWidth={selectedNode?.number === n.number ? 3 : 1.5}/>
              <text x={n.x} y={n.y - 2} textAnchor="middle" fontSize="13" fill="#e2e8f0">{n.number}</text>
              <text x={n.x} y={n.y + 13} textAnchor="middle" fontSize="9" fill="#cbd5e1">{n.entity_type}</text>
            </g>
          ))}
        </svg>
      </div>
      <div className="flex flex-wrap gap-3 text-xs text-slate-300">
        <label className="space-y-1">Select entity
          <select aria-label="Select entity" value={selectedNode?.number ?? ''}
            onChange={e => e.target.value ? select('node', Number(e.target.value)) : setSelection(null)}
            className="block max-w-full rounded border border-white/20 bg-slate-900 p-2">
            <option value="">Choose entity</option>
            {layout.nodes.map(n => <option key={n.number} value={n.number}>Entity {n.number} · {n.entity_type}</option>)}
          </select>
        </label>
        <label className="space-y-1">Select relationship
          <select aria-label="Select relationship" value={selectedEdge?.number ?? ''}
            onChange={e => e.target.value ? select('edge', Number(e.target.value)) : setSelection(null)}
            className="block max-w-full rounded border border-white/20 bg-slate-900 p-2">
            <option value="">Choose relationship</option>
            {layout.edges.map(e => <option key={e.number} value={e.number}>Relationship {e.number} · {e.from_number} → {e.to_number} · {e.evidence_kind}</option>)}
          </select>
        </label>
      </div>
      <div data-testid="graph-selection" aria-live="polite" className="space-y-1 break-all text-xs text-slate-300">
        {selectedNode ? (
          <>
            <div>Entity reference: <span className="font-mono">{selectedNode.node_id}</span></div>
            <div>Type: {selectedNode.entity_type}</div>
          </>
        ) : selectedEdge ? (
          <>
            <div>Relationship reference: <span className="font-mono">{selectedEdge.edge_id}</span></div>
            <div>Direction: {selectedEdge.from_node} → {selectedEdge.to_node}</div>
            <div>Evidence kind: {selectedEdge.evidence_kind}</div>
            {selectedEdge.relation_label && <div data-testid="controlled-graph-relation">{selectedEdge.relation_label}</div>}
            <div>Event references: {eventLink ? selectedEdge.event_ids.map((id, index) => (
              <React.Fragment key={id}>{index > 0 ? ', ' : ''}<Link to={eventLink(id)} className="underline">{id}</Link></React.Fragment>
            )) : selectedEdge.event_ids.join(', ')}</div>
            {selectedEdge.reason_id !== null && <div>Correlation Reason: {selectedEdge.reason_id}</div>}
          </>
        ) : <p>Select an entity or relationship to inspect stored references.</p>}
      </div>
    </section>
  );
}
