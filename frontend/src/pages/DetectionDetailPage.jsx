import React from 'react';
import { Link, useParams } from 'react-router-dom';
import PageHeader from '../components/PageHeader';
import ErrorState from '../components/ErrorState';
import EmptyState from '../components/EmptyState';
import EvidencePanel from '../components/EvidencePanel';
import SeverityBadge from '../components/SeverityBadge';
import Confidence from '../components/Confidence';
import Timestamp from '../components/Timestamp';
import { formatLabel } from '../utils/formatLabel';
import { findById } from '../utils/lookup';
import { maskSensitive } from '../utils/maskSensitive';
import { eventPath } from '../utils/routes';
import { sampleDetections, sampleEvents } from '../mocks/sampleData';
import LocalDetectionDetail from '../components/LocalDetectionDetail';
import { useDataMode } from '../hooks/useDataMode';
import { LOCAL } from '../utils/dataMode';

function Field({ label, children }) {
  return (
    <div className="flex items-start gap-3 text-xs">
      <div className="w-28 shrink-0 text-slate-500">{label}</div>
      <div className="min-w-0 break-all text-slate-200">{children}</div>
    </div>
  );
}

function SampleDetectionDetail({ detectionId }) {
  const detection = findById(sampleDetections, 'detection_id', detectionId);

  if (!detection) {
    return (
      <div className="space-y-6 p-2 text-left">
        <PageHeader title="Detection" backTo="/detections" backLabel="Detections" />
        <ErrorState message="Resource not found" />
      </div>
    );
  }

  const eventIds = Array.isArray(detection.event_ids) ? detection.event_ids : [];
  const relatedEvents = eventIds.map((id) => ({ id, event: findById(sampleEvents, 'event_id', id) }));
  // Evidence is shown for the first related Event that is available.
  const evidenceEvent = relatedEvents.find((r) => r.event)?.event ?? null;

  return (
    <div className="space-y-6 p-2 text-left text-slate-100">
      <PageHeader
        title={formatLabel(detection.detection_type) ?? 'Unknown type'}
        backTo="/detections"
        backLabel="Detections"
      >
        <SeverityBadge level={detection.severity} />
      </PageHeader>

      {/* Summary */}
      <div className="glass-card space-y-1.5 p-6">
        <Field label="Detection ID">
          <span className="font-mono">{detection.detection_id}</span>
        </Field>
        <Field label="Rule">
          <span className="font-mono">
            {detection.rule_id ?? 'Unknown'}
            {detection.rule_version && ` v${detection.rule_version}`}
          </span>
        </Field>
        <Field label="Detected">
          <Timestamp value={detection.detected_at} />
        </Field>
        <Field label="Assessment">{formatLabel(detection.assessment) ?? 'Unknown'}</Field>
        <Field label="Confidence">
          <Confidence value={detection.confidence} />
        </Field>
      </div>

      {/* Related Events */}
      <div className="glass-card p-6">
        <h3 className="mb-3 text-base font-semibold text-white">Related Events</h3>
        {relatedEvents.length === 0 ? (
          <EmptyState message="No events found." />
        ) : (
          <ul className="space-y-2 text-sm">
            {relatedEvents.map(({ id, event }) => (
              <li key={id}>
                {event ? (
                  <Link
                    to={eventPath(id)}
                    className="flex items-center justify-between gap-3 rounded-lg border border-white/10 p-3 transition hover:bg-white/[0.06]"
                  >
                    <span className="font-mono text-xs text-slate-200">{id}</span>
                    <span className="text-xs text-slate-500">
                      <Timestamp value={event.timestamp} />
                    </span>
                  </Link>
                ) : (
                  <div className="flex items-center justify-between gap-3 rounded-lg border border-dashed border-white/10 p-3">
                    <span className="font-mono text-xs text-slate-400">{id}</span>
                    <span className="text-xs italic text-slate-500">Not available in sample data</span>
                  </div>
                )}
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* Detection basis: reason + matched fields are masked inside EvidencePanel */}
      <div className="glass-card p-6">
        <h3 className="mb-4 text-base font-semibold text-white">Detection Basis &amp; Evidence</h3>
        {evidenceEvent ? (
          <EvidencePanel event={evidenceEvent} detection={detection} />
        ) : (
          <div className="space-y-3">
            <Field label="Reason">{detection.reason ? maskSensitive(detection.reason) : 'Unknown'}</Field>
            <p className="text-xs italic text-slate-500">
              No related Event is available, so evidence cannot be shown.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

export default function DetectionDetailPage() {
  const { detectionId } = useParams();
  const local = useDataMode() === LOCAL;
  return local
    ? <LocalDetectionDetail key={detectionId} detectionId={detectionId} />
    : <SampleDetectionDetail detectionId={detectionId} />;
}
