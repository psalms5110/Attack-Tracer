import React, { useEffect, useState } from 'react';
import EventTable from './EventTable';
import LoadingState from './LoadingState';
import ErrorState from './ErrorState';
import { buildEventsQuery } from '../utils/buildEventsQuery';
import { fetchEventsPage } from '../utils/eventsApi';

// Defaults to the existing mock response. A network call happens only after
// the user explicitly selects the local API; no sample/real records are mixed.
export default function EventsApiPreview({ sample }) {
  const [source, setSource] = useState('sample');
  const [retry, setRetry] = useState(0);
  const [status, setStatus] = useState('idle');
  const [livePage, setLivePage] = useState(null);

  useEffect(() => {
    if (source !== 'api') return undefined;
    const controller = new AbortController();
    setStatus('loading');
    setLivePage(null);

    fetchEventsPage({
      query: buildEventsQuery({}),
      signal: controller.signal,
    }).then((page) => {
      if (controller.signal.aborted) return;
      setLivePage(page);
      setStatus('success');
    }).catch(() => {
      if (controller.signal.aborted) return;
      // Do not echo API exception details (which may include private paths).
      setStatus('error');
    });
    return () => controller.abort();
  }, [source, retry]);

  const showingSample = source === 'sample';
  const currentPage = showingSample ? sample : livePage;

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-3 text-xs">
        <span className={showingSample ? 'text-amber-300' : 'text-sky-300'}>
          {showingSample ? 'Sample Events' : 'Local API Events (Events only)'}
        </span>
        <button
          type="button"
          className="rounded-md border border-white/15 bg-white/5 px-2.5 py-1 text-slate-200 hover:bg-white/10"
          disabled={!showingSample}
          onClick={() => setSource('api')}
        >
          Load local API
        </button>
        <button
          type="button"
          className="rounded-md border border-white/15 bg-white/5 px-2.5 py-1 text-slate-200 hover:bg-white/10"
          disabled={showingSample}
          onClick={() => setSource('sample')}
        >
          Use sample
        </button>
      </div>
      {!showingSample && status === 'loading' ? (
        <LoadingState message="Loading local API events..." />
      ) : !showingSample && status === 'error' ? (
        <ErrorState
          message="Local Events API is unavailable or returned an invalid response. No sample data substituted."
          onRetry={() => setRetry((value) => value + 1)}
        />
      ) : currentPage ? (
        <EventTable
          items={currentPage.items}
          total={currentPage.total}
          offset={currentPage.offset}
        />
      ) : null}
      {!showingSample && (
        <p className="text-[11px] text-slate-500">
          Only this Event table uses the local API. Summary, Detections, Incidents and Evidence
          are still samples. No live database access is attempted unless selected.
        </p>
      )}
    </div>
  );
}
