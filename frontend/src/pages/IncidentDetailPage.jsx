import React from 'react';
import LocalIncidentDetail from '../components/LocalIncidentDetail';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import PageHeader from '../components/PageHeader';
import ErrorState from '../components/ErrorState';
import EmptyState from '../components/EmptyState';
import SeverityBadge from '../components/SeverityBadge';
import StatusBadge from '../components/StatusBadge';
import Confidence from '../components/Confidence';
import Timestamp from '../components/Timestamp';
import { formatLabel } from '../utils/formatLabel';
import { maskSensitive } from '../utils/maskSensitive';
import { findById, resolveRefs } from '../utils/lookup';
import { detectionPath, eventPath } from '../utils/routes';
import AttackTimeline from '../components/AttackTimeline';
import SampleAttackPathGraph from '../components/SampleAttackPathGraph';
import {
  getSampleAttackPath,
  getSampleTimeline,
  sampleDetections,
  sampleEvents,
  sampleIncidents,
} from '../mocks/sampleData';

// Sample mode links only to records that exist in the sample data.
const sampleEventLink = (id) => (findById(sampleEvents, 'event_id', id) ? eventPath(id) : null);

const TABS = [
  { id: 'overview', label: 'Overview' },
  { id: 'timeline', label: 'Timeline' },
  { id: 'path', label: 'Attack Path' },
];

function Field({ label, children }) {
  return (
    <div className="flex items-start gap-3 text-xs">
      <div className="w-28 shrink-0 text-slate-500">{label}</div>
      <div className="min-w-0 break-all text-slate-200">{children}</div>
    </div>
  );
}

function Card({ title, children }) {
  return (
    <div className="glass-card p-6">
      <h3 className="mb-3 text-base font-semibold text-white">{title}</h3>
      {children}
    </div>
  );
}

function MissingRef({ id }) {
  return (
    <div className="flex items-center justify-between gap-3 rounded-lg border border-dashed border-white/10 p-3">
      <span className="font-mono text-xs text-slate-400">{id}</span>
      <span className="text-xs italic text-slate-500">Not available in sample data</span>
    </div>
  );
}

const rowLink =
  'flex items-center justify-between gap-3 rounded-lg border border-white/10 p-3 transition hover:bg-white/[0.06]';

function CorrelationReasons({ reasons }) {
  const list = Array.isArray(reasons) ? reasons.filter((r) => r && typeof r === 'object') : [];
  if (list.length === 0) return <EmptyState message="No correlation reasons found." />;

  return (
    <ul className="space-y-3 text-sm">
      {list.map((r, index) => (
        <li key={r.reason_id ?? `reason-${index}`} className="rounded-lg border border-white/10 p-3">
          <div className="font-mono text-[10px] text-slate-500">{r.reason_id ?? 'Unknown'}</div>
          {/* Server text shown as-is (not translated), masked for display */}
          <p className="mt-1 text-slate-200">
            {r.description ? maskSensitive(r.description) : <span className="italic text-slate-500">Unknown</span>}
          </p>
          {Array.isArray(r.event_ids) && r.event_ids.length > 0 && (
            <div className="mt-2 flex flex-wrap gap-2">
              {resolveRefs(sampleEvents, 'event_id', r.event_ids).map(({ id, item }) =>
                item ? (
                  <Link
                    key={id}
                    to={eventPath(id)}
                    className="rounded border border-white/10 bg-white/5 px-2 py-0.5 font-mono text-[11px] text-slate-300 hover:text-white"
                  >
                    {id}
                  </Link>
                ) : (
                  <span key={id} className="rounded border border-dashed border-white/10 px-2 py-0.5 font-mono text-[11px] text-slate-500">
                    {id}
                  </span>
                ),
              )}
            </div>
          )}
        </li>
      ))}
    </ul>
  );
}

function Overview({ incident }) {
  const detections = resolveRefs(sampleDetections, 'detection_id', incident.detection_ids);
  const events = resolveRefs(sampleEvents, 'event_id', incident.event_ids);

  return (
    <div className="space-y-6">
      <Card title="Correlation Reasons">
        <CorrelationReasons reasons={incident.correlation_reasons} />
      </Card>

      <Card title={`Detections (${detections.length})`}>
        {detections.length === 0 ? (
          <EmptyState message="No detections found." />
        ) : (
          <ul className="space-y-2 text-sm">
            {detections.map(({ id, item: d }) => (
              <li key={id}>
                {d ? (
                  <Link to={detectionPath(id)} className={rowLink}>
                    <span className="min-w-0">
                      <span className="block text-slate-200">{formatLabel(d.detection_type) ?? 'Unknown type'}</span>
                      <span className="font-mono text-xs text-slate-500">{id} · {d.rule_id ?? 'Unknown'}</span>
                    </span>
                    <SeverityBadge level={d.severity} />
                  </Link>
                ) : (
                  <MissingRef id={id} />
                )}
              </li>
            ))}
          </ul>
        )}
      </Card>

      <Card title={`Events (${events.length})`}>
        {events.length === 0 ? (
          <EmptyState message="No events found." />
        ) : (
          <ul className="space-y-2 text-sm">
            {events.map(({ id, item: e }) => (
              <li key={id}>
                {e ? (
                  <Link to={eventPath(id)} className={rowLink}>
                    <span className="min-w-0">
                      <span className="block font-mono text-xs text-slate-200">{id}</span>
                      <span className="text-xs text-slate-500">
                        {formatLabel(e.source_type) ?? 'Unknown'} · {formatLabel(e.event_action) ?? 'Unknown'}
                      </span>
                    </span>
                    <span className="text-xs text-slate-500"><Timestamp value={e.timestamp} /></span>
                  </Link>
                ) : (
                  <MissingRef id={id} />
                )}
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}

export default function IncidentDetailPage() {
  const { incidentId } = useParams();
  const [searchParams, setSearchParams] = useSearchParams();
  // Only the explicit ?source=local route makes a live API request.
  if (searchParams.get('source') === 'local') {
    return <LocalIncidentDetail incidentId={incidentId} />;
  }
  const incident = findById(sampleIncidents, 'incident_id', incidentId);

  if (!incident) {
    return (
      <div className="space-y-6 p-2 text-left">
        <PageHeader title="Incident" backTo="/incidents" backLabel="Incidents" />
        <ErrorState message="Resource not found" />
      </div>
    );
  }

  const requested = searchParams.get('tab');
  const tab = TABS.some((t) => t.id === requested) ? requested : 'overview';

  return (
    <div className="space-y-6 p-2 text-left text-slate-100">
      <PageHeader title={incident.title ?? 'Untitled incident'} backTo="/incidents" backLabel="Incidents">
        <StatusBadge status={incident.status} />
      </PageHeader>

      {/* Summary: Severity and Confidence are labeled separately on purpose */}
      <div className="glass-card space-y-1.5 p-6">
        <Field label="Incident ID">
          <span className="font-mono">{incident.incident_id}</span>
        </Field>
        <Field label="Time Range">
          <Timestamp value={incident.start_time} /> – <Timestamp value={incident.end_time} />
        </Field>
        <Field label="Severity">
          <SeverityBadge level={incident.severity} />
        </Field>
        <Field label="Confidence">
          <Confidence value={incident.confidence} />
        </Field>
        <p className="pt-2 text-[11px] text-slate-500">
          Reconstructed by correlation. Relationships are analysis results, not confirmed facts.
        </p>
      </div>

      {/* Tabs (state kept in the URL: ?tab=timeline) */}
      <div className="flex gap-2 border-b border-white/10">
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setSearchParams(t.id === 'overview' ? {} : { tab: t.id })}
            className={`-mb-px border-b-2 px-3 py-2 text-sm transition ${
              tab === t.id ? 'border-blue-400 text-white' : 'border-transparent text-slate-400 hover:text-white'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === 'overview' && <Overview incident={incident} />}
      {tab === 'timeline' && (
        <div className="glass-card p-6">
          <AttackTimeline
            timeline={getSampleTimeline(incident.incident_id)}
            incident={incident}
            eventLink={sampleEventLink}
          />
        </div>
      )}
      {tab === 'path' && (
        <div className="glass-card p-6">
          <SampleAttackPathGraph
            key={incident.incident_id}
            path={getSampleAttackPath(incident.incident_id)}
            incident={incident}
            eventLink={sampleEventLink}
          />
        </div>
      )}
    </div>
  );
}
