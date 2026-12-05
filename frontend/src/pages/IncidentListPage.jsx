import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import PageHeader from '../components/PageHeader';
import EmptyState from '../components/EmptyState';
import SeverityBadge from '../components/SeverityBadge';
import StatusBadge from '../components/StatusBadge';
import Confidence from '../components/Confidence';
import Timestamp from '../components/Timestamp';
import { incidentPath } from '../utils/routes';
import { sampleIncidents } from '../mocks/sampleData';
import LocalIncidentList from '../components/LocalIncidentList';
import { useDataMode } from '../hooks/useDataMode';
import { LOCAL } from '../utils/dataMode';

const count = (list) => (Array.isArray(list) ? list.length : 0);

function SampleIncidentList() {
  const navigate = useNavigate();

  return (
    <div className="space-y-6 p-2 text-left text-slate-100">
      <PageHeader
        title="Incidents"
        description="Incident candidates reconstructed by correlation. A candidate is not a confirmed incident."
      />

      <div className="glass-card p-6">
        {sampleIncidents.length === 0 ? (
          <EmptyState message="No incidents found." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[900px] text-left text-sm">
              <thead>
                <tr className="border-b border-white/10 text-[11px] uppercase tracking-wider text-slate-500">
                  <th className="px-3 py-2 font-medium">Title</th>
                  <th className="px-3 py-2 font-medium">Status</th>
                  <th className="px-3 py-2 font-medium">Start – End</th>
                  <th className="px-3 py-2 font-medium">Severity</th>
                  <th className="px-3 py-2 font-medium">Confidence</th>
                  <th className="px-3 py-2 font-medium">Detections</th>
                  <th className="px-3 py-2 font-medium">Events</th>
                </tr>
              </thead>
              <tbody>
                {sampleIncidents.map((i) => {
                  const path = incidentPath(i.incident_id);
                  return (
                    <tr
                      key={i.incident_id}
                      onClick={() => path && navigate(path)}
                      className={`border-b border-white/5 transition hover:bg-white/[0.04] ${path ? 'cursor-pointer' : ''}`}
                    >
                      <td className="max-w-[320px] px-3 py-3 align-top">
                        <div className="truncate text-slate-200" title={i.title ?? ''}>
                          {i.title ?? <span className="italic text-slate-500">Unknown</span>}
                        </div>
                        {path ? (
                          <Link to={path} className="mt-1 block font-mono text-[10px] text-slate-500 hover:text-white">
                            {i.incident_id}
                          </Link>
                        ) : (
                          <div className="mt-1 font-mono text-[10px] text-slate-500">Unknown</div>
                        )}
                      </td>
                      <td className="px-3 py-3 align-top">
                        <StatusBadge status={i.status} />
                      </td>
                      <td className="px-3 py-3 align-top text-xs text-slate-300">
                        <div className="whitespace-nowrap"><Timestamp value={i.start_time} /></div>
                        <div className="whitespace-nowrap text-slate-500"><Timestamp value={i.end_time} /></div>
                      </td>
                      <td className="px-3 py-3 align-top">
                        <SeverityBadge level={i.severity} />
                      </td>
                      <td className="px-3 py-3 align-top text-xs">
                        <Confidence value={i.confidence} />
                      </td>
                      <td className="px-3 py-3 align-top text-xs tabular-nums text-slate-400">
                        {count(i.detection_ids)}
                      </td>
                      <td className="px-3 py-3 align-top text-xs tabular-nums text-slate-400">
                        {count(i.event_ids)}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

export default function IncidentListPage() {
  const local = useDataMode() === LOCAL;
  return local ? (
    <div className="space-y-6 p-2 text-left text-slate-100">
      <PageHeader
        title="Incidents"
        mode={LOCAL}
        description="Stored correlation records from the local API. A candidate is not a confirmed incident."
      />
      <div className="glass-card p-6">
        <LocalIncidentList />
      </div>
    </div>
  ) : (
    <SampleIncidentList />
  );
}
