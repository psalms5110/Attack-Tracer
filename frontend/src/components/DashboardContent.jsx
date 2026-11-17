import React, { useState } from 'react';
import SeverityBadge from './SeverityBadge';
import Confidence from './Confidence';
import Timestamp from './Timestamp';
import EmptyState from './EmptyState';
import EventsApiPreview from './EventsApiPreview';
import LocalResultsApiPreview from './LocalResultsApiPreview';
import EventFilter from './EventFilter';
import EvidencePanel from './EvidencePanel';
import RelationshipList from './RelationshipList';
import { getSeverityBar, getSeverityRow } from '../utils/severity';
import { formatLabel } from '../utils/formatLabel';
import { buildEventsQuery } from '../utils/buildEventsQuery';
import { withEventsOffset } from '../utils/eventsPagination';
import { incidents } from '../mocks/incidents';
import { detections } from '../mocks/detections';
import { eventsResponse } from '../mocks/events';
import { syntheticWebEvent } from '../mocks/syntheticWebEvent';
import { evidence } from '../mocks/evidence';
import { attackPath } from '../mocks/attackPath';

/* ---------- Summary numbers (계약 응답에서 가져온 값만 사용) ---------- */
const stats = [
  { label: 'Events', value: eventsResponse.total, note: 'Total in sample' },
  { label: 'Detections', value: detections.length, note: 'Rule-based findings' },
  { label: 'Incidents', value: incidents.length, note: 'Correlated groups' },
];

// 이 Event를 근거로 삼은 Detection (event_ids 참조로 찾아요)
const relatedDetection = detections.find((d) =>
  (d.event_ids ?? []).includes(syntheticWebEvent.event_id)
);

/* ---------- Page ---------- */
export default function DashboardContent() {
  const [query, setQuery] = useState(buildEventsQuery({}));

  return (
    <div className="space-y-6 p-2 text-left text-slate-100">
      {/* Title */}
      <div className="border-b border-white/10 pb-4">
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-bold tracking-tight text-white">Dashboard</h1>
          <span className="rounded-md border border-amber-400/40 bg-amber-400/10 px-2 py-0.5 text-xs text-amber-300">
            Sample Data
          </span>
        </div>
        <p className="mt-1 text-sm text-slate-400">
          Overview of events, detections, and reconstructed incidents.
        </p>
      </div>

      {/* Summary cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        {stats.map((s) => (
          <div key={s.label} className="glass-card p-5">
            <div className="text-xs font-medium uppercase tracking-wider text-slate-400">
              {s.label}
            </div>
            <div className="mt-2 text-3xl font-bold tabular-nums text-white">{s.value}</div>
            <div className="mt-2 text-xs text-slate-500">{s.note}</div>
          </div>
        ))}
      </div>

      {/* Recent lists */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Recent Incidents */}
        <div className="glass-card p-6">
          <h3 className="mb-3 text-base font-semibold text-white">Recent Incidents</h3>
          {incidents.length === 0 ? (
            <EmptyState message="No incidents found." />
          ) : (
            <ul className="space-y-2.5 text-sm">
              {incidents.map((i) => (
                <li
                  key={i.incident_id}
                  className={`relative flex items-center justify-between gap-4 overflow-hidden rounded-lg border p-3 pl-5 transition hover:bg-white/[0.06] ${getSeverityRow(i.severity)}`}
                >
                  <span className={`absolute inset-y-0 left-0 w-1 ${getSeverityBar(i.severity)}`} />

                  <div className="min-w-0">
                    <div className="truncate font-medium text-slate-200">{i.title}</div>
                    <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-slate-500">
                      <span className="font-mono">{i.incident_id}</span>
                      <span>·</span>
                      <span>{i.detection_ids.length} detections</span>
                      <span>·</span>
                      <span className="capitalize">{i.status}</span>
                      <span>·</span>
                      <Timestamp value={i.start_time} />
                    </div>
                  </div>

                  <div className="flex shrink-0 items-center gap-4">
                    <div className="text-right">
                      <div className="text-[10px] uppercase tracking-wider text-slate-500">
                        Confidence
                      </div>
                      <Confidence value={i.confidence} />
                    </div>
                    <SeverityBadge level={i.severity} />
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>

        {/* Recent Detections */}
        <div className="glass-card p-6">
          <h3 className="mb-3 text-base font-semibold text-white">Recent Detections</h3>
          {detections.length === 0 ? (
            <EmptyState message="No detections found." />
          ) : (
            <ul className="space-y-2.5 text-sm">
              {detections.map((d) => (
                <li
                  key={d.detection_id}
                  className={`relative flex items-start justify-between gap-4 overflow-hidden rounded-lg border p-3 pl-5 transition hover:bg-white/[0.06] ${getSeverityRow(d.severity)}`}
                >
                  <span className={`absolute inset-y-0 left-0 w-1 ${getSeverityBar(d.severity)}`} />

                  <div className="min-w-0">
                    <div className="font-medium text-slate-200">
                      {formatLabel(d.detection_type) ?? 'Unknown type'}
                    </div>
                    <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-slate-500">
                      <span className="font-mono">{d.detection_id}</span>
                      <span>·</span>
                      <span className="font-mono">{d.rule_id}</span>
                      <span>·</span>
                      <Timestamp value={d.detected_at} />
                    </div>
                    {d.reason && (
                      <p className="mt-2 line-clamp-2 text-xs leading-relaxed text-slate-400">
                        {d.reason}
                      </p>
                    )}
                  </div>

                  <div className="flex shrink-0 flex-col items-end gap-1.5">
                    <SeverityBadge level={d.severity} />
                    {d.assessment && (
                      <span className="rounded border border-white/10 bg-white/5 px-1.5 py-0.5 text-[10px] text-slate-400">
                        {formatLabel(d.assessment)}
                      </span>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      {/* Explicit, isolated live Detection / Incident / Timeline preview */}
      <LocalResultsApiPreview />

      {/* Recent Events */}
      <div className="glass-card p-6">
        <h3 className="mb-3 text-base font-semibold text-white">Recent Events</h3>
        <EventsApiPreview
          sample={eventsResponse}
          query={query}
          onPageChange={(nextOffset) => setQuery((current) => withEventsOffset(current, nextOffset))}
        />
      </div>

      {/* Event filter sample (will move into the Events page) */}
      <div className="glass-card p-6">
        <div className="mb-4 flex items-center gap-3">
          <h3 className="text-base font-semibold text-white">Event Filter</h3>
          <span className="rounded-md border border-white/15 bg-white/5 px-2 py-0.5 text-xs text-slate-400">
            Panel sample
          </span>
        </div>
        <EventFilter
          onApply={(filters) => setQuery(buildEventsQuery(filters))}
          onReset={() => setQuery(buildEventsQuery({}))}
        />
        <div className="mt-4 break-all rounded-lg border border-white/10 bg-black/30 p-3 font-mono text-xs text-slate-300">
          GET /api/v1/events?{decodeURIComponent(query)}
        </div>
        <p className="mt-2 text-[11px] text-slate-500">
          In Sample mode this only previews the request. In Local API Events mode, Apply/Reset
          fetches filtered Events; the other Dashboard panels remain samples.
        </p>
      </div>

      {/* Relationship sample (Attack Path will use the same badge) */}
      <div className="glass-card p-6">
        <div className="mb-4 flex items-center gap-3">
          <h3 className="text-base font-semibold text-white">Relationships</h3>
          <span className="rounded-md border border-white/15 bg-white/5 px-2 py-0.5 text-xs text-slate-400">
            Panel sample
          </span>
        </div>
        <RelationshipList nodes={attackPath.nodes} edges={attackPath.edges} />
      </div>

      {/* Evidence panel sample (will move into Detection / Incident detail) */}
      <div className="glass-card p-6">
        <div className="mb-4 flex items-center gap-3">
          <h3 className="text-base font-semibold text-white">Evidence</h3>
          <span className="rounded-md border border-white/15 bg-white/5 px-2 py-0.5 text-xs text-slate-400">
            Panel sample
          </span>
        </div>
        <EvidencePanel event={syntheticWebEvent} evidence={evidence} detection={relatedDetection} />
      </div>
    </div>
  );
}