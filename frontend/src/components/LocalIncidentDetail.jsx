import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import Confidence from './Confidence';
import LocalAttackPathPanel from './LocalAttackPathPanel';
import EmptyState from './EmptyState';
import ErrorState from './ErrorState';
import LoadingState from './LoadingState';
import SeverityBadge from './SeverityBadge';
import StatusBadge from './StatusBadge';
import Timestamp from './Timestamp';
import { fetchIncidentTimeline, fetchLocalIncidentDetail, fetchIncidentDisplay } from '../utils/resultsApi';
import { useLocalRequest } from '../hooks/useLocalRequest';
import { titleLabels, reasonLabels } from '../utils/resultDisplay';
import AttackTimeline from './AttackTimeline';
import { LOCAL } from '../utils/dataMode';
import { detectionLink, eventLink, listLink } from '../utils/routes';

const localEventLink = (id) => eventLink(id, LOCAL);

const TABS = ['overview', 'timeline', 'path'];

function Section({ title, children }) {
  return (
    <section className="glass-card space-y-3 p-5">
      <h2 className="text-base font-semibold text-slate-100">{title}</h2>
      {children}
    </section>
  );
}

// Same-mode links to each referenced record. The ID text is the whole link
// label so it can be matched exactly.
function ReferenceList({ label, ids, linkFor }) {
  return (
    <Section title={`${label} (${ids.length})`}>
      {ids.length === 0
        ? <EmptyState message={`No related ${label.toLowerCase()}.`} />
        : (
          <ul className="space-y-2">
            {ids.map((id) => (
              <li key={id}>
                <Link
                  to={linkFor(id)}
                  className="flex items-center justify-between gap-3 rounded-md border border-white/10 bg-black/20 p-2 text-xs transition hover:bg-white/[0.06]"
                >
                  <span className="break-all font-mono text-slate-300">{id}</span>
                  <span aria-hidden="true" className="text-slate-500">→</span>
                </Link>
              </li>
            ))}
          </ul>
        )}
    </Section>
  );
}

/**
 * An explicit, isolated opt-in view for ?source=local.
 * All other Incident detail routes continue using the existing sample view.
 */
export default function LocalIncidentDetail({ incidentId }) {
  const [searchParams, setSearchParams] = useSearchParams();
  const requestedTab = searchParams.get('tab');
  const tab = TABS.includes(requestedTab) ? requestedTab : 'overview';

  const [attempt, setAttempt] = useState(0);
  const [detailRequest, setDetailRequest] = useState({
    key: null, status: 'idle', incident: null,
  });
  const detailKey = JSON.stringify([incidentId, attempt]);

  useEffect(() => {
    const controller = new AbortController();
    fetchLocalIncidentDetail({ incidentId, signal: controller.signal }).then((incident) => {
      if (!controller.signal.aborted) {
        setDetailRequest({ key: detailKey, status: 'success', incident });
      }
    }).catch(() => {
      if (!controller.signal.aborted) {
        setDetailRequest({ key: detailKey, status: 'error', incident: null });
      }
    });
    return () => controller.abort();
  }, [incidentId, detailKey]);

  // The key prevents stale details from another ID or retry being rendered.
  const current = detailRequest.key === detailKey
    ? detailRequest : { status: 'loading', incident: null };
  const incident = current.status === 'success' ? current.incident : null;
  const display = useLocalRequest(fetchIncidentDisplay, { incidentId, reasonIds: incident?.reasons.map(r => r.reason_id) ?? [] }, incident !== null);
  const displayData = display.status === 'success' ? display.data : null;

  const [timelineAttempt, setTimelineAttempt] = useState(0);
  const [timelineRequest, setTimelineRequest] = useState({
    key: null, status: 'idle', timeline: null,
  });
  const timelineKey = JSON.stringify([detailKey, timelineAttempt]);

  useEffect(() => {
    if (tab !== 'timeline' || !incident) return undefined;
    const controller = new AbortController();
    fetchIncidentTimeline({ incident, signal: controller.signal }).then((timeline) => {
      if (!controller.signal.aborted) {
        setTimelineRequest({ key: timelineKey, status: 'success', timeline });
      }
    }).catch(() => {
      if (!controller.signal.aborted) {
        setTimelineRequest({ key: timelineKey, status: 'error', timeline: null });
      }
    });
    return () => controller.abort();
  }, [tab, incident, timelineKey]);

  const activeTimeline = timelineRequest.key === timelineKey
    ? timelineRequest : { status: 'loading', timeline: null };

  const switchTab = (next) => {
    setSearchParams(next === 'overview'
      ? { source: 'local' }
      : { source: 'local', tab: next });
  };

  return (
    <div data-testid="local-incident-detail" className="space-y-6 p-2 text-left text-slate-100">
      <div className="border-b border-white/10 pb-4">
        <div className="mb-2 flex gap-4 text-xs">
          <Link to={listLink("/", LOCAL)} className="text-slate-400 hover:text-white">
            ← Dashboard
          </Link>
          <Link to={listLink('/incidents', LOCAL)} className="text-slate-400 hover:text-white">
            All local incidents
          </Link>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-2xl font-bold text-white">Local Incident Detail</h1>
          <span className="rounded-md border border-sky-400/40 bg-sky-400/10 px-2 py-0.5 text-xs text-sky-300">
            Local API · Read-only
          </span>
        </div>
        <p className="mt-2 text-sm text-slate-400">
          Explicitly loaded from the local FastAPI server. No sample data substituted.
        </p>
      </div>

      {current.status === 'loading' ? (
        <LoadingState message="Loading local Incident..." />
      ) : current.status === 'error' ? (
        <ErrorState
          message="Local Incident API is unavailable, the record was not found, or its response is invalid. No sample data substituted."
          onRetry={() => setAttempt((value) => value + 1)}
        />
      ) : incident ? (
        <>
          <Section title="Incident Summary">
            {display.status === 'error' ? <ErrorState message="Controlled incident explanation unavailable." onRetry={display.retry} />
              : displayData ? <p data-testid="controlled-incident-title" className="text-sm text-slate-200">{titleLabels[displayData.title_code] ?? 'Stored Incident record (no recognized display title)'}</p>
              : <LoadingState message="Loading incident explanation..." />}
            <dl className="grid gap-3 text-xs sm:grid-cols-2">
              <div><dt className="text-slate-500">Incident ID</dt><dd className="break-all font-mono">{incident.incident_id}</dd></div>
              <div><dt className="text-slate-500">Status</dt><dd><StatusBadge status={incident.status} /></dd></div>
              <div><dt className="text-slate-500">Start</dt><dd><Timestamp value={incident.start_time} /></dd></div>
              <div><dt className="text-slate-500">End</dt><dd><Timestamp value={incident.end_time} /></dd></div>
              <div><dt className="text-slate-500">Severity</dt><dd><SeverityBadge level={incident.severity} /></dd></div>
              <div><dt className="text-slate-500">Confidence</dt><dd><Confidence value={incident.confidence} /></dd></div>
            </dl>
            <p className="text-xs text-slate-500">
              A Candidate is a correlation hypothesis, not a confirmed compromise.
              Controlled summaries describe stored analysis; they do not independently verify it. Original free text and raw evidence remain hidden.
            </p>
          </Section>

          <div className="flex flex-wrap gap-3 border-b border-white/10" role="group" aria-label="Local Incident views">
            {[
              { id: 'overview', label: 'Overview' },
              { id: 'timeline', label: 'Timeline' },
              { id: 'path', label: 'Attack Path' },
            ].map((item) => (
              <button
                key={item.id}
                type="button"
                aria-pressed={tab === item.id}
                onClick={() => switchTab(item.id)}
                className={`border-b-2 px-3 py-2 text-sm ${tab === item.id
                  ? 'border-sky-400 text-white' : 'border-transparent text-slate-400 hover:text-white'}`}
              >
                {item.label}
              </button>
            ))}
          </div>

          {tab === 'overview' && (
            <div className="space-y-4">
              <Section title={`Correlation Reasons (${incident.reason_count})`}>
                {incident.reasons.length === 0 ? (
                  <EmptyState message="No correlation reasons found." />
                ) : (
                  <ul className="space-y-2">
                    {incident.reasons.map((reason) => (
                      <li key={reason.reason_id} className="rounded-md border border-white/10 bg-black/20 p-3 text-xs">
                        <p className="break-all font-mono text-slate-200">{reason.reason_id}</p>
                        <p className="mt-1 text-slate-500">{reason.event_ids.length} referenced Event(s)</p>
                        {displayData && <p data-testid="controlled-correlation-reason" className="mt-1 text-slate-300">
                          {reasonLabels[displayData.reasons.find(r => r.reason_id === reason.reason_id)?.reason_code] ?? 'No recognized display explanation for this stored reason.'}
                        </p>}
                        {/* Each reason's own event_ids. A linked Detection is not claimed as its cause. */}
                        <div className="mt-2 flex flex-wrap gap-2">
                          {reason.event_ids.map((id) => (
                            <Link
                              key={id}
                              to={localEventLink(id)}
                                                            className="rounded border border-sky-400/30 bg-sky-500/10 px-2 py-0.5 font-mono text-[11px] text-sky-300 underline-offset-2 transition hover:border-sky-300/60 hover:bg-sky-500/20 hover:text-white hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-sky-300"
                            >
                              ↳ {id}
                            </Link>
                          ))}
                        </div>
                      </li>
                    ))}
                  </ul>
                )}
              </Section>
              <ReferenceList
                label="Detections"
                ids={incident.detection_ids}
                linkFor={(id) => detectionLink(id, LOCAL)}
              />
              <ReferenceList label="Events" ids={incident.event_ids} linkFor={localEventLink} />
              <p className="text-xs text-slate-500">
                Links open the Local API detail pages. Attackers, affected hosts and compromise are not inferred
                from IDs.
              </p>
            </div>
          )}

          {tab === 'timeline' && (
            <Section title="Local Incident Timeline">
              {activeTimeline.status === 'loading' ? (
                <LoadingState message="Loading local Incident timeline..." />
              ) : activeTimeline.status === 'error' ? (
                <ErrorState
                  message="Local Timeline API is unavailable or its Event references do not match this Incident."
                  onRetry={() => setTimelineAttempt((value) => value + 1)}
                />
              ) : activeTimeline.timeline ? (
                <AttackTimeline
                  timeline={activeTimeline.timeline}
                  incident={incident}
                  eventLink={localEventLink}
                  testId="local-detail-timeline"
                />
              ) : null}
              <p className="text-xs text-slate-500">
                Event references and observed timestamps only. This is not a confirmed attack path.
              </p>
            </Section>
          )}

          {tab === 'path' && <LocalAttackPathPanel incident={incident} />}
        </>
      ) : null}
    </div>
  );
}
