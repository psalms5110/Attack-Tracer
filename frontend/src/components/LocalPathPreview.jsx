import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import AttackPathGraph from './AttackPathGraph';
import EmptyState from './EmptyState';
import ErrorState from './ErrorState';
import LoadingState from './LoadingState';
import { useLocalRequest } from '../hooks/useLocalRequest';
import { fetchIncidentPathPreview } from '../utils/resultsApi';
import { LOCAL } from '../utils/dataMode';
import { eventLink, incidentLink } from '../utils/routes';

const localEventLink = (id) => eventLink(id, LOCAL);

// Dashboard Attack Path preview (요청서 1.6). Nothing is requested until an
// Incident is chosen. "No incidents", "no stored path" and API errors stay distinct.
export default function LocalPathPreview({ incidents }) {
  const [selectedId, setSelectedId] = useState(null);
  const preview = useLocalRequest(fetchIncidentPathPreview, { incidentId: selectedId }, selectedId !== null);

  if (incidents.status === 'error') return <EmptyState message="Incidents are unavailable, so no path can be previewed." />;
  if (incidents.status !== 'success') return <LoadingState message="Loading incidents..." />;
  if (incidents.data.items.length === 0) return <EmptyState message="No incidents found." />;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2" role="group" aria-label="Choose an incident">
        {incidents.data.items.map((i) => (
          <button
            key={i.incident_id}
            type="button"
            aria-pressed={selectedId === i.incident_id}
            onClick={() => setSelectedId(i.incident_id)}
            className={`rounded-md border px-2.5 py-1 font-mono text-xs transition ${
              selectedId === i.incident_id
                ? 'border-sky-400/40 bg-sky-500/20 text-white'
                : 'border-white/10 bg-white/5 text-slate-300 hover:bg-white/10'
            }`}
          >
            {i.incident_id}
          </button>
        ))}
      </div>

      {selectedId === null ? (
        <p className="text-xs text-slate-500">Choose an incident to preview its stored Attack Path.</p>
      ) : preview.status === 'error' ? (
        <ErrorState message="Attack Path preview is unavailable or returned invalid references. No sample data substituted." onRetry={preview.retry} />
      ) : preview.status !== 'success' ? (
        <LoadingState message="Loading stored Attack Path..." />
      ) : (
        <>
          <div className="flex flex-wrap gap-4 text-xs">
            <Link to={incidentLink(selectedId, LOCAL)} className="text-slate-300 hover:text-white">View Incident →</Link>
            <Link to={incidentLink(selectedId, LOCAL, 'path')} className="text-slate-300 hover:text-white">View Attack Path →</Link>
          </div>
          {preview.data.graph.status === 'missing' ? (
            <EmptyState message="No Attack Path stored for this incident." />
          ) : (
            <AttackPathGraph
              key={selectedId}
              path={{ incident_id: selectedId, nodes: preview.data.graph.nodes, edges: preview.data.graph.edges }}
              incident={{
                incident_id: selectedId,
                event_ids: preview.data.incident.event_ids,
                correlation_reasons: preview.data.incident.reasons,
              }}
              eventLink={localEventLink}
            />
          )}
        </>
      )}
    </div>
  );
}
