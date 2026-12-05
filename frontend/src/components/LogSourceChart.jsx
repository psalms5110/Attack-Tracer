import React from 'react';
import { Link } from 'react-router-dom';
import EmptyState from './EmptyState';
import { buildSourceDistribution } from '../utils/logSource';
import { listLink } from '../utils/routes';

// Horizontal bars of Event counts per Log Source (요청서 1.2).
// Selecting a source opens the Events list filtered by that source_type.
export default function LogSourceChart({ total, counts, mode, scopeNote }) {
  const view = buildSourceDistribution(total, counts);

  if (view.status === 'invalid') return <EmptyState message="Log source counts are not available." />;

  return (
    <div className="space-y-3">
      {view.status === 'empty' && <p className="text-xs text-slate-500">No events stored yet. Ratios are N/A.</p>}
      <ul className="space-y-3">
        {view.rows.map((r) => (
          <li key={r.type}>
            <Link
              to={listLink('/events', mode, { source_type: r.type })}
              className="block rounded-lg p-2 transition hover:bg-white/[0.04]"
              aria-label={`${r.label} (${r.category}): ${r.count} events. Open filtered events.`}
            >
              <div className="mb-1 flex items-baseline justify-between gap-3 text-xs">
                {/* Category first (same names as the dashboard pipeline), then the
                    stored source_type value as-is, so tool-name casing never varies. */}
                <span className="text-slate-200">
                  {r.category} <span className="ml-1 font-mono text-[11px] text-slate-500">{r.type}</span>
                </span>
                <span className="tabular-nums text-slate-300">
                  {r.count}
                  <span className="ml-2 text-slate-500">
                    {r.ratio === null ? 'N/A' : `${(r.ratio * 100).toFixed(1)}%`}
                  </span>
                </span>
              </div>
              <div className="h-2 overflow-hidden rounded-full bg-white/5">
                <div className="h-full rounded-full bg-sky-400/70" style={{ width: `${Math.round(r.width * 100)}%` }} />
              </div>
            </Link>
          </li>
        ))}
      </ul>
      <p className="text-[11px] text-slate-500">
        {view.mismatch
          ? 'Counts changed while loading, so ratios are omitted. Try again to refresh.'
          : scopeNote}
        {' '}A count of 0 does not mean a sensor is down.
      </p>
    </div>
  );
}