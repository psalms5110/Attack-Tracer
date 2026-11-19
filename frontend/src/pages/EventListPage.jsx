import React, { useState } from 'react';
import PageHeader from '../components/PageHeader';
import EventFilter from '../components/EventFilter';
import EventsApiPreview from '../components/EventsApiPreview';
import { buildEventsQuery } from '../utils/buildEventsQuery';
import { withEventsOffset } from '../utils/eventsPagination';
import { eventsResponse } from '../mocks/events';

export default function EventListPage() {
  const [query, setQuery] = useState(buildEventsQuery({}));

  return (
    <div className="space-y-6 p-2 text-left text-slate-100">
      <PageHeader
        title="Events"
        description="Normalized observations from each log source. Events are not security judgments."
      />

      <div className="glass-card p-6">
        <EventFilter
          onApply={(filters) => setQuery(buildEventsQuery(filters))}
          onReset={() => setQuery(buildEventsQuery({}))}
        />
        <div className="mt-4 break-all rounded-lg border border-white/10 bg-black/30 p-3 font-mono text-xs text-slate-300">
          GET /api/v1/events?{decodeURIComponent(query)}
        </div>
      </div>

      <div className="glass-card p-6">
        <EventsApiPreview
          sample={eventsResponse}
          query={query}
          onPageChange={(nextOffset) => setQuery((current) => withEventsOffset(current, nextOffset))}
        />
      </div>
    </div>
  );
}
