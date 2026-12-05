import React from 'react';
import { Link } from 'react-router-dom';
import { listLink } from '../utils/routes';
import { LOCAL } from '../utils/dataMode';
import { getSeverityBar, getSeverityLabel } from '../utils/severity';
import { detectionRatio } from '../utils/detectionStatistics';

function Distribution({ title, rows, field, total, testId, scope, local }) {
  const severity = field === 'severity';
  return (
    <section className="glass-card min-w-0 space-y-3 p-6" data-testid={testId}>
      <div>
        <h3 className="text-base font-semibold text-white">{title}</h3>
        <p className="mt-1 text-[11px] text-slate-500">{scope} · {total} Detection records</p>
      </div>
      {total === 0 && <p className="text-xs text-slate-400">No detections found. Ratios are N/A.</p>}
      <ul className="space-y-3">
        {rows.map((row) => {
          const key = row[field];
          const ratio = detectionRatio(row.count, total);
          const label = severity ? getSeverityLabel(key) : key === 'other' ? 'Other' : key;
          return (
            <li key={key} data-testid="detection-stat-bucket" data-bucket={key} data-count={row.count}>
              <div className="mb-1 flex items-baseline justify-between gap-3 text-xs">
                {local && !(severity && key === 'unknown') ? (
                  <Link to={listLink('/detections', LOCAL, { [field]: key })}
                    className="text-sky-300 underline underline-offset-2"
                    aria-label={label + ': open filtered detections'}>{label}</Link>
                ) : <span className="text-slate-200">{label}</span>}
                <span className="tabular-nums text-slate-300">
                  {row.count}<span className="ml-2 text-slate-500">{ratio === null ? 'N/A' : ratio.toFixed(1) + '%'}</span>
                </span>
              </div>
              <div aria-hidden="true" className="h-2 overflow-hidden rounded-full bg-white/5">
                <div className={'h-full rounded-full ' + (severity ? getSeverityBar(key) : 'bg-sky-400/70')}
                  style={{ width: (ratio ?? 0) + '%' }} />
              </div>
            </li>
          );
        })}
      </ul>
      <p className="text-[11px] text-slate-500">Counts of Detection records, not confirmed attacks.</p>
    </section>
  );
}

// Both charts consume the same validated snapshot; no separate requests or
// client-side pagination aggregates. Local links use server filters; Sample is separate.
export default function DetectionStatisticsCharts({ statistics, scope, local = false }) {
  return (
    <div data-testid="detection-statistics" data-total={statistics.total} className="grid grid-cols-1 gap-6 lg:grid-cols-2">
      <Distribution title="Detection Rule Distribution" rows={statistics.by_rule} field="rule_id"
        total={statistics.total} testId="detection-rule-distribution" scope={scope} local={local} />
      <Distribution title="Detection Severity Distribution" rows={statistics.by_severity} field="severity"
        total={statistics.total} testId="detection-severity-distribution" scope={scope} local={local} />
    </div>
  );
}
