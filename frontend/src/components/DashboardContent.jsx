import React from 'react';
import { Link } from 'react-router-dom';
import SeverityBadge from './SeverityBadge';
import Confidence from './Confidence';
import Timestamp from './Timestamp';
import EmptyState from './EmptyState';
import LocalResultsApiPreview from './LocalResultsApiPreview';
import RelationshipList from './RelationshipList';
import { getSeverityBar, getSeverityRow } from '../utils/severity';
import { formatLabel } from '../utils/formatLabel';
import { detectionPath, incidentPath } from '../utils/routes';
import { incidents } from '../mocks/incidents';
import { detections } from '../mocks/detections';
import { eventsResponse } from '../mocks/events';
import { attackPath } from '../mocks/attackPath';
import LocalDashboard from './LocalDashboard';
import LogSourceChart from './LogSourceChart';
import { LOG_SOURCES, sampleSourceCounts } from '../utils/logSource';
import { sampleDetectionStatistics } from '../utils/detectionStatistics';
import DetectionStatisticsCharts from './DetectionStatisticsCharts';
import { useDataMode } from '../hooks/useDataMode';
import { LOCAL } from '../utils/dataMode';
import { ScrollIcon, ShieldWarningIcon, SirenIcon } from '@phosphor-icons/react';
import AnalysisPipeline from './AnalysisPipeline';

/* ---------- Summary numbers (계약 응답에서 가져온 값만 사용) ---------- */
// Breakdown chips count the sample records themselves; no trends or scores.
const countBy = (items, key) => {
  const counts = new Map();
  for (const item of items) {
    const value = item?.[key];
    if (value) counts.set(value, (counts.get(value) ?? 0) + 1);
  }
  return [...counts.entries()].sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0));
};

const sourceCounts = sampleSourceCounts(eventsResponse.items);

const pipelineStages = [
  {
    key: 'events', label: 'Events', value: eventsResponse.total, caption: 'Normalized logs', to: '/events', Icon: ScrollIcon,
    details: LOG_SOURCES.map((src) => ({ label: src.category, value: sourceCounts[src.type] })),
  },
  {
    key: 'detections', label: 'Detections', value: detections.length, caption: 'Rule-based findings', to: '/detections', Icon: ShieldWarningIcon,
    details: countBy(detections, 'rule_id').map(([rule, count]) => ({ label: rule, value: count })),
  },
  {
    key: 'incidents', label: 'Incidents', value: incidents.length, caption: 'Correlated groups', to: '/incidents', Icon: SirenIcon,
    details: countBy(incidents, 'status').map(([status, count]) => ({ label: formatLabel(status) ?? 'Unknown', value: count })),
  },
];

/* ---------- Page ---------- */
// Sample mode keeps the existing mock Dashboard (and the isolated Local preview
// used by the browser regression tests). Local mode shows API data only.
export default function DashboardContent() {
  return useDataMode() === LOCAL ? <LocalDashboard /> : <SampleDashboard />;
}

function SampleDashboard() {
  return (
    <div className="space-y-6 p-2 text-left text-slate-100">
      {/* Title */}
      <div className="border-b border-white/10 pb-4">
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-bold tracking-tight text-white">Dashboard</h1>
          <span className="rounded-md border border-amber-400/40 bg-amber-400/10 px-2 py-0.5 text-xs text-amber-300">
            Sample Data
          </span>
        </div>
        <p className="mt-1 text-sm text-slate-400">
          Overview of events, detections, and reconstructed incidents.
        </p>
      </div>

      {/* Summary as the analysis flow: Events -> Detections -> Incidents */}
      <AnalysisPipeline
        stages={pipelineStages}
        links={['Rule matching', 'Correlation']}
        note="Sample records only. Incidents are candidates, not confirmed attacks."
      />

      {/* Recent lists */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Recent Incidents */}
        <div className="glass-card p-6">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-base font-semibold text-white">Recent Incidents</h3>
            <Link to="/incidents" className="text-xs text-slate-400 hover:text-white">
              View all →
            </Link>
          </div>
          {incidents.length === 0 ? (
            <EmptyState message="No incidents found." />
          ) : (
            <ul className="space-y-2.5 text-sm">
              {incidents.map((i) => (
                <li key={i.incident_id}>
                  <Link
                    to={incidentPath(i.incident_id) ?? '/incidents'}
                    className={`relative flex items-center justify-between gap-4 overflow-hidden rounded-lg border p-3 pl-5 transition hover:bg-white/[0.06] ${getSeverityRow(i.severity)}`}
                  >
                  <span className={`absolute inset-y-0 left-0 w-1 ${getSeverityBar(i.severity)}`} />

                  <div className="min-w-0">
                    <div className="truncate font-medium text-slate-200">{i.title}</div>
                    <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-slate-500">
                      <span className="font-mono">{i.incident_id}</span>
                      <span>·</span>
                      <span>{i.detection_ids.length} detections</span>
                      <span>·</span>
                      <span className="capitalize">{i.status}</span>
                      <span>·</span>
                      <Timestamp value={i.start_time} />
                    </div>
                  </div>

                  <div className="flex shrink-0 items-center gap-4">
                    <div className="text-right">
                      <div className="text-[10px] uppercase tracking-wider text-slate-500">
                        Confidence
                      </div>
                      <Confidence value={i.confidence} />
                    </div>
                    <SeverityBadge level={i.severity} />
                  </div>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </div>

        {/* Recent Detections */}
        <div className="glass-card p-6">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-base font-semibold text-white">Recent Detections</h3>
            <Link to="/detections" className="text-xs text-slate-400 hover:text-white">
              View all →
            </Link>
          </div>
          {detections.length === 0 ? (
            <EmptyState message="No detections found." />
          ) : (
            <ul className="space-y-2.5 text-sm">
              {detections.map((d) => (
                <li key={d.detection_id}>
                  <Link
                    to={detectionPath(d.detection_id) ?? '/detections'}
                    className={`relative flex items-start justify-between gap-4 overflow-hidden rounded-lg border p-3 pl-5 transition hover:bg-white/[0.06] ${getSeverityRow(d.severity)}`}
                  >
                    <span className={`absolute inset-y-0 left-0 w-1 ${getSeverityBar(d.severity)}`} />

                    <div className="min-w-0">
                      <div className="font-medium text-slate-200">
                        {formatLabel(d.detection_type) ?? 'Unknown type'}
                      </div>
                      <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-slate-500">
                        <span className="font-mono">{d.detection_id}</span>
                        <span>·</span>
                        <span className="font-mono">{d.rule_id}</span>
                        <span>·</span>
                        <Timestamp value={d.detected_at} />
                      </div>
                      {d.reason && (
                        <p className="mt-2 line-clamp-2 text-xs leading-relaxed text-slate-400">
                          {d.reason}
                        </p>
                      )}
                    </div>

                    <div className="flex shrink-0 flex-col items-end gap-1.5">
                      <SeverityBadge level={d.severity} />
                      {d.assessment && (
                        <span className="rounded border border-white/10 bg-white/5 px-1.5 py-0.5 text-[10px] text-slate-400">
                          {formatLabel(d.assessment)}
                        </span>
                      )}
                    </div>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      {/* Log Source distribution from the sample Event list only */}
      <div className="glass-card p-6">
        <div className="mb-3 flex items-center gap-3">
          <h3 className="text-base font-semibold text-white">Log Source Distribution</h3>
          <span className="rounded-md border border-white/15 bg-white/5 px-2 py-0.5 text-xs text-slate-400">Panel sample</span>
        </div>
        <LogSourceChart
          total={eventsResponse.items.length}
          counts={sampleSourceCounts(eventsResponse.items)}
          mode="sample"
          scopeNote="Counted from the sample Event list only."
        />
      </div>

      <DetectionStatisticsCharts statistics={sampleDetectionStatistics(detections)} scope="Sample records only" />

      {/* Explicit, isolated live Detection / Incident / Timeline preview */}
      <LocalResultsApiPreview />

      {/* Relationship sample (Attack Path will use the same badge) */}
      <div className="glass-card p-6">
        <div className="mb-4 flex items-center gap-3">
          <h3 className="text-base font-semibold text-white">Relationships</h3>
          <span className="rounded-md border border-white/15 bg-white/5 px-2 py-0.5 text-xs text-slate-400">
            Panel sample
          </span>
        </div>
        <RelationshipList nodes={attackPath.nodes} edges={attackPath.edges} />
      </div>
    </div>
  );
}
