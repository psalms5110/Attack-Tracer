import React, { useState } from 'react';
import PageHeader from '../components/PageHeader';
import EventFilter from '../components/EventFilter';
import EventsApiPreview from '../components/EventsApiPreview';
import { buildEventsQuery } from '../utils/buildEventsQuery';
import { withEventsOffset } from '../utils/eventsPagination';
import { eventsResponse } from '../mocks/events';
import { useDataMode } from '../hooks/useDataMode';
import { useSearchParams } from 'react-router-dom';
import { isLogSourceType } from '../utils/logSource';
import { LOCAL } from '../utils/dataMode';

function EventListContent() {
  const mode = useDataMode();
  const local = mode === LOCAL;
  // A valid ?source_type= (from the Dashboard chart) pre-fills the filter.
  const [searchParams] = useSearchParams();
  const requestedSource = searchParams.get('source_type');
  const initialSource = isLogSourceType(requestedSource) ? requestedSource : '';
  const [query, setQuery] = useState(buildEventsQuery({ source_type: initialSource }));

  return (
    <div className="space-y-6 p-2 text-left text-slate-100">
      <PageHeader
        title="Events"
        mode={mode}
        description="Normalized observations from each log source. Events are not security judgments."
      />

      <div className="glass-card p-6">
        <EventFilter
          initialSourceType={initialSource}
          onApply={(filters) => setQuery(buildEventsQuery(filters))}
          onReset={() => setQuery(buildEventsQuery({}))}
        />
        {/* Request preview is debug information, folded by default (요청서 4.1) */}
        <details className="mt-4 text-xs text-slate-500">
          <summary className="cursor-pointer select-none">Request details</summary>
          <div className="mt-2 break-all rounded-lg border border-white/10 bg-black/30 p-3 font-mono text-slate-300">
            GET /api/v1/events?{decodeURIComponent(query)}
          </div>
        </details>
      </div>

      <div className="glass-card p-6">
        <EventsApiPreview
          key={mode}
          initialSource={local ? 'api' : 'sample'}
          allowSample={!local}
          sample={eventsResponse}
          query={query}
          onPageChange={(nextOffset) => setQuery((current) => withEventsOffset(current, nextOffset))}
        />
      </div>
    </div>
  );
}

// Remount when the data mode or the requested source changes, so a new
// ?source_type= link always starts from a fresh filter and first page.
export default function EventListPage() {
  const mode = useDataMode();
  const [searchParams] = useSearchParams();
  return <EventListContent key={`${mode}:${searchParams.get('source_type') ?? ''}`} />;
}
