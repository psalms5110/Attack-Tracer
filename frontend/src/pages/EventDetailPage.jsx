import React from 'react';
import { useSearchParams } from 'react-router-dom';
import LocalEventDetail from '../components/LocalEventDetail';
import { Link, useParams } from 'react-router-dom';
import PageHeader from '../components/PageHeader';
import ErrorState from '../components/ErrorState';
import EmptyState from '../components/EmptyState';
import EvidencePanel from '../components/EvidencePanel';
import SeverityBadge from '../components/SeverityBadge';
import Timestamp from '../components/Timestamp';
import { formatLabel } from '../utils/formatLabel';
import { findById, detectionsForEvent } from '../utils/lookup';
import { detectionPath } from '../utils/routes';
import { sampleDetections, sampleEvents } from '../mocks/sampleData';

export default function EventDetailPage() {
  const { eventId } = useParams();
  const [searchParams] = useSearchParams();
  // All regular Event detail routes remain sample-only.
  if (searchParams.get('source') === 'local') {
    return <LocalEventDetail eventId={eventId} />;
  }
  const event = findById(sampleEvents, 'event_id', eventId);

  if (!event) {
    return (
      <div className="space-y-6 p-2 text-left">
        <PageHeader title="Event" backTo="/events" backLabel="Events" />
        <ErrorState message="Resource not found" />
        <p className="text-xs text-slate-500">
          Detail pages use sample data until API integration. Events loaded from the local API
          may not have a sample detail yet.
        </p>
      </div>
    );
  }

  const related = detectionsForEvent(sampleDetections, event.event_id);

  return (
    <div className="space-y-6 p-2 text-left text-slate-100">
      <PageHeader
        title={event.event_id}
        backTo="/events"
        backLabel="Events"
        description={
          <>
            <Timestamp value={event.timestamp} /> · {formatLabel(event.source_type) ?? 'Unknown'}
          </>
        }
      />

      {/* Detections that reference this Event via event_ids */}
      <div className="glass-card p-6">
        <h3 className="mb-3 text-base font-semibold text-white">Related Detections</h3>
        {related.length === 0 ? (
          <EmptyState message="No detections found." />
        ) : (
          <ul className="space-y-2 text-sm">
            {related.map((d) => (
              <li key={d.detection_id}>
                <Link
                  to={detectionPath(d.detection_id)}
                  className="flex items-center justify-between gap-3 rounded-lg border border-white/10 p-3 transition hover:bg-white/[0.06]"
                >
                  <span className="min-w-0">
                    <span className="block text-slate-200">
                      {formatLabel(d.detection_type) ?? 'Unknown type'}
                    </span>
                    <span className="font-mono text-xs text-slate-500">
                      {d.detection_id} · {d.rule_id}
                    </span>
                  </span>
                  <SeverityBadge level={d.severity} />
                </Link>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* Event fields + evidence (masked inside EvidencePanel) */}
      <div className="glass-card p-6">
        <h3 className="mb-4 text-base font-semibold text-white">Event &amp; Evidence</h3>
        <EvidencePanel event={event} />
      </div>
    </div>
  );
}
