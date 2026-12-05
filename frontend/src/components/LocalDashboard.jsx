import React from 'react';
import { Link } from 'react-router-dom';
import Confidence from './Confidence';
import EmptyState from './EmptyState';
import ErrorState from './ErrorState';
import LoadingState from './LoadingState';
import SeverityBadge from './SeverityBadge';
import StatusBadge from './StatusBadge';
import Timestamp from './Timestamp';
import { useLocalRequest } from '../hooks/useLocalRequest';
import { fetchCollectionTotal, fetchDetectionsPage, fetchIncidentsPage, fetchSourceDistribution, fetchDetectionStatistics } from '../utils/resultsApi';
import LogSourceChart from './LogSourceChart';
import LocalPathPreview from './LocalPathPreview';
import DetectionStatisticsCharts from './DetectionStatisticsCharts';
import { formatLabel } from '../utils/formatLabel';
import { getSeverityBar, getSeverityRow } from '../utils/severity';
import { LOCAL } from '../utils/dataMode';
import { LOG_SOURCES } from '../utils/logSource';
import { ScrollIcon, ShieldWarningIcon, SirenIcon } from '@phosphor-icons/react';
import AnalysisPipeline from './AnalysisPipeline';
import { fetchIncidentStatusCounts } from '../utils/incidentStatusCounts';
import { detectionLink, incidentLink, listLink } from '../utils/routes';

const RECENT = 5;

// Breakdown chips reuse data the dashboard already requests (Log Source
// totals, Detection statistics). Incident Records use per-status totals from
// the filtered Incidents list API, since there is no Incident statistics API.
const otherLabel = (rule) => (rule === 'other' ? 'Other' : rule);

function RecentPanel({ title, to, request, empty, children }) {
  return (
    <div className="glass-card p-6">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-base font-semibold text-white">{title}</h3>
        <Link to={listLink(to, LOCAL)} className="text-xs text-slate-400 hover:text-white">
          View all →
        </Link>
      </div>
      {request.status === 'error' ? (
        <ErrorState message={`${title} are unavailable. No sample data substituted.`} onRetry={request.retry} />
      ) : request.status !== 'success' ? (
        <LoadingState message={`Loading ${title.toLowerCase()}...`} />
      ) : request.data.items.length === 0 ? (
        <EmptyState message={empty} />
      ) : (
        <ul className="space-y-2.5 text-sm">{children(request.data.items)}</ul>
      )}
    </div>
  );
}

const rowClass = (severity) =>
  `relative flex items-center justify-between gap-4 overflow-hidden rounded-lg border p-3 pl-5 transition hover:bg-white/[0.06] ${getSeverityRow(severity)}`;

export default function LocalDashboard() {
  const incidents = useLocalRequest(fetchIncidentsPage, { limit: RECENT, offset: 0 });
  const detections = useLocalRequest(fetchDetectionsPage, { limit: RECENT, offset: 0 });
  const sources = useLocalRequest(fetchSourceDistribution, {});
  const statistics = useLocalRequest(fetchDetectionStatistics, {});
  // Total stored Incident records (candidates may share Events), not attack count.
  const totals = {
    events: useLocalRequest(fetchCollectionTotal, { collection: 'events' }),
    detections: useLocalRequest(fetchCollectionTotal, { collection: 'detections' }),
    incidents: useLocalRequest(fetchCollectionTotal, { collection: 'incidents' }),
  };
  const incidentStatus = useLocalRequest(fetchIncidentStatusCounts, {});

  const stage = (collection, label, to, Icon, details) => ({
    key: collection,
    label,
    to: listLink(to, LOCAL),
    Icon,
    testId: `local-total-${collection}`,
    status: totals[collection].status,
    value: totals[collection].status === 'success' ? totals[collection].data : null,
    onRetry: totals[collection].retry,
    details,
  });

  const stages = [
    stage('events', 'Events', '/events', ScrollIcon,
      sources.status === 'success'
        ? LOG_SOURCES.map((src) => ({ label: src.category, value: sources.data.counts[src.type] }))
        : []),
    stage('detections', 'Detections', '/detections', ShieldWarningIcon,
      statistics.status === 'success'
        ? statistics.data.by_rule.filter((r) => r.count > 0).map((r) => ({ label: otherLabel(r.rule_id), value: r.count }))
        : []),
    stage('incidents', 'Incident Records', '/incidents', SirenIcon,
      incidentStatus.status === 'success'
        ? incidentStatus.data.filter((r) => r.count > 0).map((r) => ({ label: r.label, value: r.count }))
        : []),
  ];

  return (
    <div className="space-y-6 p-2 text-left text-slate-100" data-testid="local-dashboard">
      <div className="border-b border-white/10 pb-4">
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-bold tracking-tight text-white">Dashboard</h1>
          <span className="rounded-md border border-sky-400/40 bg-sky-400/10 px-2 py-0.5 text-xs text-sky-300">
            Local API · Read-only
          </span>
        </div>
        <p className="mt-1 text-sm text-slate-400">
          Snapshot of stored analysis results. Not live monitoring.
        </p>
      </div>

      <AnalysisPipeline
        stages={stages}
        links={['Rule matching', 'Correlation']}
        note="Stored API snapshot. Incident records are candidates, not confirmed attacks."
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <RecentPanel title="Recent Incidents" to="/incidents" request={incidents} empty="No incidents found.">
          {(items) => items.map((i) => (
            <li key={i.incident_id}>
              <Link to={incidentLink(i.incident_id, LOCAL)} className={rowClass(i.severity)}>
                <span className={`absolute inset-y-0 left-0 w-1 ${getSeverityBar(i.severity)}`} />
                <div className="min-w-0">
                  <div className="truncate font-mono text-xs text-slate-200">{i.incident_id}</div>
                  <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-slate-500">
                    <StatusBadge status={i.status} />
                    <Timestamp value={i.start_time} />
                    <span>–</span>
                    <Timestamp value={i.end_time} />
                  </div>
                  <div className="mt-1 text-xs text-slate-500">
                    {i.event_ids.length} events · {i.detection_ids.length} detections · {i.reason_count} reasons
                  </div>
                </div>
                <div className="flex shrink-0 items-center gap-4">
                  <div className="text-right">
                    <div className="text-[10px] uppercase tracking-wider text-slate-500">Confidence</div>
                    <Confidence value={i.confidence} />
                  </div>
                  <SeverityBadge level={i.severity} />
                </div>
              </Link>
            </li>
          ))}
        </RecentPanel>

        <RecentPanel title="Recent Detections" to="/detections" request={detections} empty="No detections found.">
          {(items) => items.map((d) => (
            <li key={d.detection_id}>
              <Link to={detectionLink(d.detection_id, LOCAL)} className={rowClass(d.severity)}>
                <span className={`absolute inset-y-0 left-0 w-1 ${getSeverityBar(d.severity)}`} />
                <div className="min-w-0">
                  <div className="font-medium text-slate-200">{formatLabel(d.detection_type) ?? 'Unknown type'}</div>
                  <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-slate-500">
                    <span className="font-mono">{d.rule_id}</span>
                    <span>·</span>
                    <Timestamp value={d.detected_at} />
                    <span>·</span>
                    <span>{d.event_ids.length} events</span>
                  </div>
                </div>
                <div className="flex shrink-0 flex-col items-end gap-1.5">
                  <SeverityBadge level={d.severity} />
                  <span className="rounded border border-white/10 bg-white/5 px-1.5 py-0.5 text-[10px] text-slate-400">
                    {formatLabel(d.assessment)}
                  </span>
                </div>
              </Link>
            </li>
          ))}
        </RecentPanel>
      </div>

      <div data-testid="local-detection-statistics">
        {statistics.status === 'error' ? (
          <ErrorState message="Detection statistics are unavailable. No sample data substituted." onRetry={statistics.retry} />
        ) : statistics.status !== 'success' ? (
          <LoadingState message="Loading detection statistics..." />
        ) : (
          <DetectionStatisticsCharts statistics={statistics.data} scope="Stored API snapshot" local />
        )}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="glass-card p-6" data-testid="local-log-source-chart">
          <h3 className="mb-3 text-base font-semibold text-white">Log Source Distribution</h3>
          {sources.status === 'error' ? (
            <ErrorState message="Log source counts are unavailable. No sample data substituted." onRetry={sources.retry} />
          ) : sources.status !== 'success' ? (
            <LoadingState message="Loading log source counts..." />
          ) : (
            <LogSourceChart
              total={sources.data.total}
              counts={sources.data.counts}
              mode={LOCAL}
              scopeNote="Counts are each source's Events API total; ratios use the overall Events total."
            />
          )}
        </div>

        <div className="glass-card p-6" data-testid="local-path-preview">
          <h3 className="mb-1 text-base font-semibold text-white">Attack Path Preview</h3>
          <p className="mb-4 text-[11px] text-slate-500">Stored relationships for one recent incident.</p>
          <LocalPathPreview incidents={incidents} />
        </div>
      </div>
    </div>
  );
}
