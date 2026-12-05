import React from 'react';
import { Link } from 'react-router-dom';
import EmptyState from './EmptyState';
import ErrorState from './ErrorState';
import Timestamp from './Timestamp';
import { formatLabel } from '../utils/formatLabel';
import { maskSensitive } from '../utils/maskSensitive';
import { buildTimelineView } from '../utils/timeline';

// Vertical Timeline for both data modes. Shows only the items in the response,
// in the server's order. Missing stages are not filled in and the order is not
// presented as cause and effect. `eventLink(id)` returns a same-mode path or null.
export default function AttackTimeline({ timeline, incident, eventLink, testId }) {
  const view = buildTimelineView(timeline, incident);

  if (view.status === 'unavailable') return <EmptyState message="No timeline found." />;
  if (view.status === 'empty') return <EmptyState message="No timeline events found." />;
  if (view.status === 'mismatch') {
    return <ErrorState message="Timeline does not match this incident. Nothing is shown." />;
  }

  return (
    <div>
      <p className="mb-5 text-[11px] text-slate-500">
        Events in this incident by observed time (UTC), in the order the server returned.
        Order alone does not show cause and effect, and not every event is an attack.
      </p>

      <ul data-testid={testId} className="relative space-y-5 border-l border-white/10 pl-6">
        {view.items.map((item, index) => {
          const path = eventLink ? eventLink(item.eventId) : null;
          const title = item.label
            ? maskSensitive(item.label)
            : item.category ? `${formatLabel(item.category)} event` : 'Unknown';
          return (
            <li key={`${item.eventId}-${index}`} className="relative">
              <span className="absolute -left-[29px] top-1.5 h-2.5 w-2.5 rounded-full border border-blue-300/60 bg-blue-500/40" />

              <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs">
                <span className={item.validTime ? 'text-slate-300' : 'italic text-slate-500'}>
                  {item.validTime ? <Timestamp value={item.observedAt} /> : 'Unknown time'}
                </span>
                {item.sameTimeAsPrevious && (
                  <span className="rounded border border-white/10 px-1.5 py-0.5 text-[10px] text-slate-500">
                    Same time as previous
                  </span>
                )}
                {item.category && (
                  <span className="rounded border border-white/10 bg-white/5 px-1.5 py-0.5 text-[10px] text-slate-400">
                    {formatLabel(item.category)}
                  </span>
                )}
              </div>

              <div className="mt-1 text-sm text-slate-100">{title}</div>

              <div className="mt-1 text-xs">
                {path ? (
                  <Link to={path} className="font-mono text-slate-400 hover:text-white">
                    <span>{item.eventId}</span>
                    <span aria-hidden="true"> →</span>
                  </Link>
                ) : (
                  <span className="font-mono text-slate-500">
                    <span>{item.eventId}</span>
                    <span className="italic"> (not available in this mode)</span>
                  </span>
                )}
              </div>

              {item.outsideIncident && (
                <p className="mt-1 text-xs text-amber-300/80">
                  This event is not listed in the incident&apos;s event_ids. Check the data contract.
                </p>
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );
}
