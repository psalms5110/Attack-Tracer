import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { localIncidentPath } from '../utils/routes';
import Confidence from './Confidence';
import EmptyState from './EmptyState';
import ErrorState from './ErrorState';
import LoadingState from './LoadingState';
import SeverityBadge from './SeverityBadge';
import Timestamp from './Timestamp';
import { fetchIncidentTimeline, fetchResultsOverview } from '../utils/resultsApi';

// Isolated opt-in panel: legacy Dashboard cards remain sample-only.
// Never show free-text reasons, raw evidence, matched_fields or API error bodies.
export default function LocalResultsApiPreview() {
  const [enabled, setEnabled] = useState(false);
  const [retry, setRetry] = useState(0);
  const [overview, setOverview] = useState({ status: 'idle', data: null });
  const [selectedId, setSelectedId] = useState(null);
  const [timelineRetry, setTimelineRetry] = useState(0);
  const [timeline, setTimeline] = useState({ status: 'idle', data: null });

  useEffect(() => {
    if (!enabled) return undefined;
    const controller = new AbortController();
    setOverview({ status: 'loading', data: null });
    fetchResultsOverview({ signal: controller.signal }).then((data) => {
      if (!controller.signal.aborted) setOverview({ status: 'success', data });
    }).catch(() => {
      if (!controller.signal.aborted) setOverview({ status: 'error', data: null });
    });
    return () => controller.abort();
  }, [enabled, retry]);

  const selected = enabled && overview.status === 'success'
    ? overview.data.incidents.items.find((item) => item.incident_id === selectedId)
    : null;

  useEffect(() => {
    if (!selected) return undefined;
    const controller = new AbortController();
    setTimeline({ status: 'loading', data: null });
    fetchIncidentTimeline({ incident: selected, signal: controller.signal }).then((data) => {
      if (!controller.signal.aborted) setTimeline({ status: 'success', data });
    }).catch(() => {
      if (!controller.signal.aborted) setTimeline({ status: 'error', data: null });
    });
    return () => controller.abort();
  }, [selected, timelineRetry]);

  function hide() {
    setEnabled(false);
    setSelectedId(null);
    setOverview({ status: 'idle', data: null });
    setTimeline({ status: 'idle', data: null });
  }

  return (
    <section data-testid="local-results-preview" className="glass-card space-y-4 p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-white">Local Detection / Incident API Preview</h3>
          <p className="mt-1 text-xs text-slate-400">
            Read-only local PostgreSQL results. Other Dashboard panels remain samples.
          </p>
        </div>
        {!enabled ? (
          <button
            type="button"
            onClick={() => setEnabled(true)}
            className="rounded-md border border-blue-400/30 bg-blue-500/15 px-3 py-2 text-xs font-medium text-sky-200 hover:bg-blue-500/25"
          >
            Load local results
          </button>
        ) : (
          <button
            type="button"
            onClick={hide}
            className="rounded-md border border-white/15 bg-white/5 px-3 py-2 text-xs text-slate-200 hover:bg-white/10"
          >
            Hide local results
          </button>
        )}
      </div>

      {!enabled ? (
        <p className="text-xs text-slate-500">
          Not connected. Click to request local Detection and Incident summaries.
        </p>
      ) : overview.status === 'loading' ? (
        <LoadingState message="Loading local results..." />
      ) : overview.status === 'error' ? (
        <ErrorState
          message="Local Results API is unavailable or returned invalid data. No sample results substituted."
          onRetry={() => {
            setSelectedId(null);
            setTimeline({ status: 'idle', data: null });
            setRetry((value) => value + 1);
          }}
        />
      ) : overview.status === 'success' ? (
        <div className="space-y-5">
          <div className="flex flex-wrap gap-3 text-xs text-sky-300">
            <span>Local API · {overview.data.detections.total} Detection findings</span>
            <span>Local API · {overview.data.incidents.total} Incident candidates / records</span>
          </div>
          <p className="text-[11px] text-slate-500">
            Showing at most the first 20 of each; no automatic paging or Mock fallback.
            Free-text reasons and evidence payloads are not displayed.
          </p>
          <div className="grid gap-4 lg:grid-cols-2">
            <div className="rounded-xl border border-white/10 bg-black/20 p-4">
              <h4 className="mb-3 text-sm font-semibold text-slate-200">Local Detections</h4>
              {overview.data.detections.items.length === 0 ? (
                <EmptyState message="No local detections." />
              ) : (
                <ul data-testid="local-detection-list" className="space-y-3">
                  {overview.data.detections.items.map((detection) => (
                    <li key={detection.detection_id} className="space-y-2 rounded-lg border border-white/10 p-3 text-xs">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-mono text-slate-300">{detection.rule_id}</span>
                        <SeverityBadge level={detection.severity} />
                      </div>
                      <div className="break-all font-mono text-[11px] text-slate-400">{detection.detection_id}</div>
                      <div className="text-slate-400">
                        {detection.assessment} · {detection.event_ids.length} linked Event(s)
                      </div>
                      <div className="text-slate-500"><Timestamp value={detection.detected_at} /></div>
                    </li>
                  ))}
                </ul>
              )}
            </div>
            <div className="rounded-xl border border-white/10 bg-black/20 p-4">
              <h4 className="mb-3 text-sm font-semibold text-slate-200">Local Incidents</h4>
              {overview.data.incidents.items.length === 0 ? (
                <EmptyState message="No local incidents." />
              ) : (
                <ul data-testid="local-incident-list" className="space-y-3">
                  {overview.data.incidents.items.map((incident) => (
                    <li key={incident.incident_id} className="space-y-2 rounded-lg border border-white/10 p-3 text-xs">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="text-slate-300">Status: {incident.status}</span>
                        <SeverityBadge level={incident.severity} />
                      </div>
                      <div className="break-all font-mono text-[11px] text-slate-400">{incident.incident_id}</div>
                      <div className="text-slate-400">
                        {incident.event_ids.length} Event(s) · {incident.detection_ids.length} Detection(s)
                        · {incident.reason_count} Correlation Reason(s)
                      </div>
                      <div className="text-slate-500">
                        Confidence: <Confidence value={incident.confidence} />
                      </div>
                      <div className="flex flex-wrap gap-2">
                        <button
                          type="button"
                          onClick={() => {
                            setSelectedId(incident.incident_id);
                            setTimeline({ status: 'loading', data: null });
                          }}
                          className="rounded-md border border-white/15 px-2.5 py-1.5 text-sky-200 hover:bg-white/5"
                        >
                          View timeline
                        </button>
                        <Link
                          to={localIncidentPath(incident.incident_id)}
                          className="rounded-md border border-sky-400/30 bg-sky-400/10 px-2.5 py-1.5 text-sky-200 hover:bg-sky-400/20"
                        >
                          View local detail
                        </Link>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          {selected && (
            <div className="rounded-xl border border-blue-400/20 bg-black/20 p-4">
              <h4 className="mb-2 text-sm font-semibold text-slate-200">Local Incident Timeline</h4>
              <p className="mb-3 break-all font-mono text-[11px] text-slate-500">
                {selected.incident_id}
              </p>
              {timeline.status === 'loading' ? (
                <LoadingState message="Loading incident timeline..." />
              ) : timeline.status === 'error' ? (
                <ErrorState
                  message="Local Timeline API is unavailable or its Event references do not match the selected Incident."
                  onRetry={() => setTimelineRetry((value) => value + 1)}
                />
              ) : timeline.status === 'success' ? (
                <div>
                  <p className="mb-2 text-xs text-sky-300">{timeline.data.items.length} Timeline events</p>
                  <ul data-testid="local-timeline-list" className="space-y-2">
                    {timeline.data.items.map((item) => (
                      <li key={item.event_id} className="rounded-md border border-white/10 p-3 text-xs text-slate-300">
                        <Timestamp value={item.observed_at} />
                        <span className="mx-2 text-slate-600">·</span>
                        {item.event_category}
                        <div className="mt-1 break-all font-mono text-[11px] text-slate-500">
                          {item.event_id}
                        </div>
                      </li>
                    ))}
                  </ul>
                </div>
              ) : null}
              <p className="mt-3 text-[11px] text-slate-500">
                Timeline shows recorded Event references, not a confirmed attack path.
              </p>
            </div>
          )}
        </div>
      ) : null}
    </section>
  );
}
