import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import ErrorState from './ErrorState';
import LoadingState from './LoadingState';
import Timestamp from './Timestamp';
import { fetchControlledEventDetail, fetchLocalEvidenceMetadata } from '../utils/eventsApi';
import { eventActionLabel } from '../utils/observationDisplay';
import { LOCAL } from '../utils/dataMode';
import { listLink } from '../utils/routes';

function EvidenceMetadata({ event }) {
  const [attempt, setAttempt] = useState(0);
  const [request, setRequest] = useState({ key: null, status: 'idle', evidence: null });
  const key = JSON.stringify([event.event_id, attempt]);

  useEffect(() => {
    if (attempt === 0) return undefined;
    const controller = new AbortController();
    fetchLocalEvidenceMetadata({
      event, signal: controller.signal,
    }).then((evidence) => {
      if (!controller.signal.aborted) {
        setRequest({ key, status: 'success', evidence });
      }
    }).catch(() => {
      if (!controller.signal.aborted) {
        setRequest({ key, status: 'error', evidence: null });
      }
    });
    return () => controller.abort();
  }, [event, attempt, key]);

  const active = request.key === key ? request : { status: attempt ? 'loading' : 'idle' };
  return (
    <section data-testid="local-evidence-metadata" className="glass-card space-y-3 p-5">
      <h2 className="text-base font-semibold text-white">Evidence metadata · Local API</h2>
      <p className="text-xs leading-relaxed text-slate-400">
        This view requests server-projected metadata only. Raw references, record locators
        and log contents are not returned in its HTTP response. Full Evidence requires a
        separate server token gate; user-level authorization is not implemented.
      </p>
      {active.status === 'idle' ? (
        <button
          type="button"
          onClick={() => setAttempt(1)}
          className="rounded-lg border border-sky-400/40 bg-sky-500/10 px-3 py-2 text-xs text-sky-200"
        >
          Load evidence metadata
        </button>
      ) : active.status === 'loading' ? (
        <LoadingState message="Loading evidence metadata..." />
      ) : active.status === 'error' ? (
        <ErrorState
          message="Evidence API unavailable, Event mismatch or response invalid. No sample substituted."
          onRetry={() => setAttempt((value) => value + 1)}
        />
      ) : active.status === 'success' && active.evidence ? (
        <dl className="grid gap-3 text-xs sm:grid-cols-2">
          <div><dt className="text-slate-500">Event matched</dt><dd>Yes</dd></div>
          <div><dt className="text-slate-500">Source</dt><dd>{active.evidence.source_type}</dd></div>
          <div><dt className="text-slate-500">Raw reference exists</dt><dd>{active.evidence.has_raw_reference ? 'Yes' : 'No'}</dd></div>
          <div><dt className="text-slate-500">Sanitized record available</dt><dd>{active.evidence.has_redacted_record ? 'Yes' : 'No'}</dd></div>
          <div><dt className="text-slate-500">Server redaction applied</dt><dd>{active.evidence.redacted ? 'Yes' : 'No'}</dd></div>
        </dl>
      ) : null}
    </section>
  );
}

/**
 * Explicit /events/:id?source=local detail mode.
 * The sample Event detail component is not changed.
 */
export default function LocalEventDetail({ eventId }) {
  const [retry, setRetry] = useState(0);
  const [request, setRequest] = useState({ key: null, status: 'loading', event: null });
  const key = JSON.stringify([eventId, retry]);

  useEffect(() => {
    const controller = new AbortController();
    fetchControlledEventDetail({ eventId, signal: controller.signal }).then((event) => {
      if (!controller.signal.aborted) {
        setRequest({ key, status: 'success', event });
      }
    }).catch(() => {
      if (!controller.signal.aborted) {
        setRequest({ key, status: 'error', event: null });
      }
    });
    return () => controller.abort();
  }, [eventId, key]);

  const current = request.key === key ? request : { status: 'loading', event: null };

  return (
    <div data-testid="local-event-detail" className="space-y-6 p-2 text-left text-slate-100">
      <div className="border-b border-white/10 pb-4">
        <Link to={listLink('/events', LOCAL)} className="mb-2 inline-block text-xs text-slate-400 hover:text-white">
          ← Events
        </Link>
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-2xl font-bold">Local Event Detail</h1>
          <span className="rounded-md border border-sky-400/40 bg-sky-400/10 px-2 py-0.5 text-xs text-sky-200">
            Local API · Read-only
          </span>
        </div>
        <p className="mt-2 text-xs text-slate-400">No sample records are substituted.</p>
      </div>
      {current.status === 'loading' ? (
        <LoadingState message="Loading local Event..." />
      ) : current.status === 'error' ? (
        <ErrorState
          message="Local Event API unavailable or the Event ID/response is invalid. No sample substituted."
          onRetry={() => setRetry((value) => value + 1)}
        />
      ) : current.event ? (
        <>
          <section className="glass-card space-y-3 p-5">
            <h2 className="text-base font-semibold">Event summary</h2>
            <dl className="grid gap-3 text-xs sm:grid-cols-2">
              <div><dt className="text-slate-500">Event ID</dt><dd className="break-all font-mono">{current.event.event_id}</dd></div>
              <div><dt className="text-slate-500">Timestamp</dt><dd><Timestamp value={current.event.timestamp} /></dd></div>
              <div><dt className="text-slate-500">Source type</dt><dd>{current.event.source_type}</dd></div>
              <div><dt className="text-slate-500">Event category</dt><dd>{current.event.event_category}</dd></div>
              <div><dt className="text-slate-500">Observation</dt><dd data-testid="controlled-event-action">{eventActionLabel(current.event.event_category, current.event.action_code) ?? 'Unclassified observation'}</dd></div>
              {current.event.action_code === 'http_request' && <>
                <div><dt className="text-slate-500">HTTP method</dt><dd data-testid="controlled-http-method">{current.event.http_method ?? 'Unavailable'}</dd></div>
                <div><dt className="text-slate-500">HTTP status</dt><dd data-testid="controlled-http-status">{current.event.http_status ?? 'Unavailable'}</dd></div>
              </>}
            </dl>
            <p className="text-xs text-slate-500">
              Network addresses, ports, user/process names, URL paths and arbitrary action strings are excluded by this detail endpoint. An observation alone is not a security verdict.
            </p>
          </section>
          <EvidenceMetadata key={current.event.event_id} event={current.event} />
        </>
      ) : null}
    </div>
  );
}
