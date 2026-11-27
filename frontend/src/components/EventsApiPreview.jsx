import React, { useEffect, useState } from 'react';
import EventTable from './EventTable';
import LoadingState from './LoadingState';
import ErrorState from './ErrorState';
import { eventsPageNavigation } from '../utils/eventsPagination';
import { fetchEventsPage } from '../utils/eventsApi';

// Defaults to the existing mock response. A network call happens only after
// the user explicitly selects the local API; no sample/real records are mixed.
export default function EventsApiPreview({ sample, query, onPageChange, initialSource = 'sample', allowSample = true }) {
  // Local data mode starts on the API and hides the switch back to samples.
  const [source, setSource] = useState(initialSource === 'api' ? 'api' : 'sample');
  const [retry, setRetry] = useState(0);
  // Couple every result to the exact request query: changing filters/pages
  // cannot display an older page while the next request is still loading.
  const [request, setRequest] = useState({ query: null, status: 'idle', page: null });

  useEffect(() => {
    if (source !== 'api') return undefined;
    const controller = new AbortController();
    setRequest({ query, status: 'loading', page: null });

    fetchEventsPage({
      query,
      signal: controller.signal,
    }).then((page) => {
      if (controller.signal.aborted) return;
      setRequest({ query, status: 'success', page });
    }).catch(() => {
      if (controller.signal.aborted) return;
      // Do not echo API exception details (which may include private paths).
      setRequest({ query, status: 'error', page: null });
    });
    return () => controller.abort();
  }, [source, query, retry]);

  const showingSample = source === 'sample';
  const active = request.query === query
    ? request
    : { query, status: 'loading', page: null };
  const currentPage = showingSample ? sample : active.page;
  const navigation = !showingSample && active.status === 'success' && active.page
    ? eventsPageNavigation(active.page)
    : null;

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-3 text-xs">
        <span className={showingSample ? 'text-amber-300' : 'text-sky-300'}>
          {showingSample ? 'Sample Events' : 'Local API Events (Events only)'}
        </span>
        {allowSample && (
          <>
            <button
              type="button"
              className="rounded-md border border-white/15 bg-white/5 px-2.5 py-1 text-slate-200 hover:bg-white/10"
              disabled={!showingSample}
              onClick={() => {
                setRequest({ query, status: 'loading', page: null });
                setSource('api');
              }}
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
          </>
        )}
      </div>
      {!showingSample && active.status === 'loading' ? (
        <LoadingState message="Loading local API events..." />
      ) : !showingSample && active.status === 'error' ? (
        <ErrorState
          message="Local Events API is unavailable or returned an invalid response. No sample data substituted."
          onRetry={() => setRetry((value) => value + 1)}
        />
      ) : currentPage ? (
        <EventTable
          items={currentPage.items}
          total={currentPage.total}
          offset={currentPage.offset}
          detailSource={showingSample ? 'sample' : 'local'}
        />
      ) : null}
      {navigation && (
        <div className="flex flex-wrap items-center justify-between gap-3 text-xs text-slate-400">
          <span>Page {navigation.page} · {active.page.total} matching Events</span>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={!navigation.hasPrevious}
              onClick={() => onPageChange?.(navigation.previousOffset)}
              className="rounded-md border border-white/15 px-3 py-1.5 text-slate-200 disabled:cursor-not-allowed disabled:opacity-40"
            >
              Previous
            </button>
            <button
              type="button"
              disabled={!navigation.hasNext}
              onClick={() => onPageChange?.(navigation.nextOffset)}
              className="rounded-md border border-white/15 px-3 py-1.5 text-slate-200 disabled:cursor-not-allowed disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </div>
      )}
      {!showingSample && (
        <p className="text-[11px] text-slate-500">
          Only this Event table uses the local API; Apply/Reset filters and page navigation trigger
          read-only requests in API mode. Other Dashboard panels remain samples.
        </p>
      )}
    </div>
  );
}
