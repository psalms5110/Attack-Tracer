import React, { useEffect, useState } from 'react';
import EmptyState from './EmptyState';
import ErrorState from './ErrorState';
import EvidenceKindBadge from './EvidenceKindBadge';
import LoadingState from './LoadingState';
import { fetchLocalAttackPath } from '../utils/resultsApi';
import AttackPathGraph from './AttackPathGraph';
import { LOCAL } from '../utils/dataMode';
import { eventLink } from '../utils/routes';

const localEventLink = (id) => eventLink(id, LOCAL);

function Vertex({ node }) {
  return (
    <div className="min-w-0 flex-1 rounded-lg border border-white/15 bg-white/[0.04] p-3">
      <div className="text-[11px] uppercase tracking-wider text-slate-400">{node.entity_type}</div>
      <div className="break-all font-mono text-xs text-slate-200">{node.node_id}</div>
    </div>
  );
}

function PathEdges({ graph }) {
  const byId = new Map(graph.nodes.map((node) => [node.node_id, node]));
  return (
    <div className="space-y-4">
      <p className="text-xs text-slate-400">
        {graph.nodes.length} referenced entities · {graph.edges.length} recorded relationships.
        An arrow represents a stored relationship, not a confirmed attack sequence.
      </p>
      {graph.edges.length === 0
        ? <EmptyState message="No relationships recorded for this path." />
        : (
          <ul data-testid="local-attack-path-edges" className="space-y-3">
            {graph.edges.map((edge) => (
              <li
                key={edge.edge_id}
                className={`rounded-xl border bg-black/20 p-4 ${
                  edge.evidence_kind === 'observed'
                    ? 'border-solid border-emerald-400/30'
                    : 'border-dashed border-violet-400/40'
                }`}
              >
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <span className="break-all font-mono text-xs text-slate-400">{edge.edge_id}</span>
                  <EvidenceKindBadge kind={edge.evidence_kind} />
                </div>
                <div className="flex flex-col items-stretch gap-2 sm:flex-row sm:items-center">
                  <Vertex node={byId.get(edge.from_node)} />
                  <div aria-label="Stored relationship direction" className="text-center text-lg text-slate-400">
                    <span aria-hidden="true">→</span>
                  </div>
                  <Vertex node={byId.get(edge.to_node)} />
                </div>
                <div className="mt-3 space-y-1 break-all text-xs text-slate-400">
                  <div>Event references: <span className="font-mono">{edge.event_ids.join(', ')}</span></div>
                  {edge.reason_id !== null && (
                    <div>Correlation Reason: <span className="font-mono">{edge.reason_id}</span></div>
                  )}
                </div>
              </li>
            ))}
          </ul>
        )}
      <p className="text-xs text-slate-500">
        Observed = recorded evidence reference; Inferred = analyst correlation hypothesis.
        Raw entity labels, free-text relations and raw logs are deliberately hidden.
        Event references are not links to sample records.
      </p>
    </div>
  );
}

export default function LocalAttackPathPanel({ incident }) {
  const [attempt, setAttempt] = useState(0);
  const [request, setRequest] = useState({
    key: null, status: 'loading', graph: null,
  });
  const key = JSON.stringify([incident.incident_id, attempt]);

  useEffect(() => {
    const controller = new AbortController();
    fetchLocalAttackPath({ incident, signal: controller.signal }).then((graph) => {
      if (!controller.signal.aborted) {
        setRequest({ key, status: graph.status, graph });
      }
    }).catch(() => {
      if (!controller.signal.aborted) {
        setRequest({ key, status: 'error', graph: null });
      }
    });
    return () => controller.abort();
  }, [incident, key]);

  const active = request.key === key
    ? request : { status: 'loading', graph: null };

  return (
    <section className="glass-card space-y-3 p-5" data-testid="local-attack-path">
      <h2 className="text-base font-semibold text-slate-100">Local Attack Path</h2>
      {active.status === 'loading'
        ? <LoadingState message="Loading stored Attack Path..." />
        : active.status === 'error'
          ? (
            <ErrorState
              message="Local Attack Path API is unavailable or returned invalid references. No sample data substituted."
              onRetry={() => setAttempt((value) => value + 1)}
            />
          ) : active.status === 'missing'
            ? <EmptyState message="No Attack Path has been stored for this Incident." />
            : active.graph
              ? (
                <>
                  {/* Graph view of the same validated projection (no labels / relations). */}
                  <AttackPathGraph
                    key={incident.incident_id}
                    path={{ incident_id: incident.incident_id, nodes: active.graph.nodes, edges: active.graph.edges }}
                    incident={{
                      incident_id: incident.incident_id,
                      event_ids: incident.event_ids,
                      correlation_reasons: incident.reasons,
                    }}
                    eventLink={localEventLink}
                  />
                  <h3 className="pt-2 text-sm font-semibold text-slate-200">Relationship list</h3>
                  <PathEdges graph={active.graph} />
                </>
              )
              : null}
    </section>
  );
}
