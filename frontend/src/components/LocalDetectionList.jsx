import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import Confidence from './Confidence';
import EmptyState from './EmptyState';
import ErrorState from './ErrorState';
import LoadingState from './LoadingState';
import Pager from './Pager';
import LocalResultFilters from './LocalResultFilters';
import SeverityBadge from './SeverityBadge';
import Timestamp from './Timestamp';
import { useLocalRequest } from '../hooks/useLocalRequest';
import { fetchDetectionsPage } from '../utils/resultsApi';
import { formatLabel } from '../utils/formatLabel';
import { LOCAL } from '../utils/dataMode';
import { detectionLink } from '../utils/routes';

const LIMIT = 20;

// GET /api/v1/detections (optional filters + limit / offset; server order detected_at DESC).
export default function LocalDetectionList() {
  return (
    <LocalResultFilters collection="detections">
      {(filters, key) => <FilteredList key={key} filters={filters} />}
    </LocalResultFilters>
  );
}

function FilteredList({ filters }) {
  const navigate = useNavigate();
  const [offset, setOffset] = useState(0);
  const page = useLocalRequest(fetchDetectionsPage, { limit: LIMIT, offset, filters });

  if (page.status === 'error') {
    return <ErrorState message="Local Detections API is unavailable or returned an invalid page. No sample data substituted." onRetry={page.retry} />;
  }
  if (page.status !== 'success') return <LoadingState message="Loading local detections..." />;
  if (page.data.items.length === 0 && offset === 0) return <EmptyState message="No detections found." />;

  return (
    <div data-testid="local-detection-table">
      <div className="overflow-x-auto">
        <table className="w-full min-w-[720px] text-left text-sm">
          <thead>
            <tr className="border-b border-white/10 text-[11px] uppercase tracking-wider text-slate-500">
              <th className="px-3 py-2 font-medium">Detected</th>
              <th className="px-3 py-2 font-medium">Type</th>
              <th className="px-3 py-2 font-medium">Severity</th>
              <th className="px-3 py-2 font-medium">Rule</th>
              <th className="px-3 py-2 font-medium">Assessment</th>
              <th className="px-3 py-2 font-medium">Confidence</th>
              <th className="px-3 py-2 font-medium">Events</th>
            </tr>
          </thead>
          <tbody>
            {page.data.items.map((d) => {
              const path = detectionLink(d.detection_id, LOCAL);
              return (
                <tr key={d.detection_id} onClick={() => navigate(path)} className="cursor-pointer border-b border-white/5 transition hover:bg-white/[0.04]">
                  <td className="px-3 py-3 align-top">
                    <div className="whitespace-nowrap text-xs text-slate-200"><Timestamp value={d.detected_at} /></div>
                    {/* Long IDs are clipped on screen only; the full ID stays in the text and the tooltip */}
                    <Link to={path} title={d.detection_id} className="mt-1 block max-w-[13rem] truncate font-mono text-[10px] text-slate-500 hover:text-white">{d.detection_id}</Link>
                  </td>
                  <td className="whitespace-nowrap px-3 py-3 align-top text-xs text-slate-300">{formatLabel(d.detection_type) ?? 'Unknown'}</td>
                  <td className="px-3 py-3 align-top"><SeverityBadge level={d.severity} /></td>
                  <td className="whitespace-nowrap px-3 py-3 align-top font-mono text-xs text-slate-300">
                    {d.rule_id}{d.rule_version && <span className="text-slate-500"> v{d.rule_version}</span>}
                  </td>
                  <td className="px-3 py-3 align-top text-xs text-slate-400">{formatLabel(d.assessment)}</td>
                  <td className="px-3 py-3 align-top text-xs"><Confidence value={d.confidence} /></td>
                  <td className="px-3 py-3 align-top text-xs tabular-nums text-slate-400">{d.event_ids.length}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <Pager page={page.data} onChange={setOffset} noun="detections" />
    </div>
  );
}
