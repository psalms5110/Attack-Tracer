import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import Confidence from './Confidence';
import EmptyState from './EmptyState';
import ErrorState from './ErrorState';
import LoadingState from './LoadingState';
import Pager from './Pager';
import LocalResultFilters from './LocalResultFilters';
import SeverityBadge from './SeverityBadge';
import StatusBadge from './StatusBadge';
import Timestamp from './Timestamp';
import { useLocalRequest } from '../hooks/useLocalRequest';
import { fetchIncidentsPage } from '../utils/resultsApi';
import { LOCAL } from '../utils/dataMode';
import { incidentLink } from '../utils/routes';

const LIMIT = 20;

// GET /api/v1/incidents (optional filters + limit / offset; server order start_time DESC).
// Titles are free text and stay hidden until a safe display contract exists.
export default function LocalIncidentList() {
  return (
    <LocalResultFilters collection="incidents">
      {(filters, key) => <FilteredList key={key} filters={filters} />}
    </LocalResultFilters>
  );
}

function FilteredList({ filters }) {
  const navigate = useNavigate();
  const [offset, setOffset] = useState(0);
  const page = useLocalRequest(fetchIncidentsPage, { limit: LIMIT, offset, filters });

  if (page.status === 'error') {
    return <ErrorState message="Local Incidents API is unavailable or returned an invalid page. No sample data substituted." onRetry={page.retry} />;
  }
  if (page.status !== 'success') return <LoadingState message="Loading local incidents..." />;
  if (page.data.items.length === 0 && offset === 0) return <EmptyState message="No incidents found." />;

  return (
    <div data-testid="local-incident-table">
      <div className="overflow-x-auto">
        <table className="w-full min-w-[760px] text-left text-sm">
          <thead>
            <tr className="border-b border-white/10 text-[11px] uppercase tracking-wider text-slate-500">
              <th className="px-3 py-2 font-medium">Incident</th>
              <th className="px-3 py-2 font-medium">Status</th>
              <th className="px-3 py-2 font-medium">Start – End</th>
              <th className="px-3 py-2 font-medium">Severity</th>
              <th className="px-3 py-2 font-medium">Confidence</th>
              <th className="px-3 py-2 font-medium">Events</th>
              <th className="px-3 py-2 font-medium">Detections</th>
              <th className="px-3 py-2 font-medium">Reasons</th>
            </tr>
          </thead>
          <tbody>
            {page.data.items.map((i) => {
              const path = incidentLink(i.incident_id, LOCAL);
              return (
                <tr key={i.incident_id} onClick={() => navigate(path)} className="cursor-pointer border-b border-white/5 transition hover:bg-white/[0.04]">
                  <td className="px-3 py-3 align-top">
                    {/* Long IDs are clipped on screen only; the full ID stays in the text and the tooltip */}
                    <Link to={path} title={i.incident_id} className="block max-w-[15rem] truncate font-mono text-xs text-slate-200 hover:text-white">{i.incident_id}</Link>
                  </td>
                  <td className="px-3 py-3 align-top"><StatusBadge status={i.status} /></td>
                  <td className="px-3 py-3 align-top text-xs text-slate-300">
                    <div className="whitespace-nowrap"><Timestamp value={i.start_time} /></div>
                    <div className="whitespace-nowrap text-slate-500"><Timestamp value={i.end_time} /></div>
                  </td>
                  <td className="px-3 py-3 align-top"><SeverityBadge level={i.severity} /></td>
                  <td className="px-3 py-3 align-top text-xs"><Confidence value={i.confidence} /></td>
                  <td className="px-3 py-3 align-top text-xs tabular-nums text-slate-400">{i.event_ids.length}</td>
                  <td className="px-3 py-3 align-top text-xs tabular-nums text-slate-400">{i.detection_ids.length}</td>
                  <td className="px-3 py-3 align-top text-xs tabular-nums text-slate-400">{i.reason_count}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <Pager page={page.data} onChange={setOffset} noun="incident records" />
    </div>
  );
}
