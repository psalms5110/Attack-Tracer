import React from 'react';
import { Link } from 'react-router-dom';
import Confidence from './Confidence';
import ErrorState from './ErrorState';
import LoadingState from './LoadingState';
import SeverityBadge from './SeverityBadge';
import Timestamp from './Timestamp';
import { useLocalRequest } from '../hooks/useLocalRequest';
import { fetchLocalDetectionDetail, fetchDetectionDisplay } from '../utils/resultsApi';
import { basisLabels } from '../utils/resultDisplay';
import { formatLabel } from '../utils/formatLabel';
import { LOCAL } from '../utils/dataMode';
import { eventLink, listLink } from '../utils/routes';

function Field({ label, children }) {
  return (
    <div className="flex items-start gap-3 text-xs">
      <div className="w-28 shrink-0 text-slate-500">{label}</div>
      <div className="min-w-0 break-all text-slate-200">{children}</div>
    </div>
  );
}

// GET /api/v1/detections/{id}. reason / matched_fields are not forwarded until
// the Backend sanitizing policy and Frontend display contract are agreed.
export default function LocalDetectionDetail({ detectionId }) {
  const request = useLocalRequest(fetchLocalDetectionDetail, { detectionId });
  const d = request.status === 'success' ? request.data : null;
  const display = useLocalRequest(fetchDetectionDisplay, { detectionId }, d !== null);

  return (
    <div data-testid="local-detection-detail" className="space-y-6 p-2 text-left text-slate-100">
      <div className="border-b border-white/10 pb-4">
        <Link to={listLink('/detections', LOCAL)} className="mb-2 inline-block text-xs text-slate-400 hover:text-white">
          ← Detections
        </Link>
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-2xl font-bold text-white">
            {d ? formatLabel(d.detection_type) ?? 'Unknown type' : 'Local Detection Detail'}
          </h1>
          {d && <SeverityBadge level={d.severity} />}
          <span className="rounded-md border border-sky-400/40 bg-sky-400/10 px-2 py-0.5 text-xs text-sky-300">
            Local API · Read-only
          </span>
        </div>
      </div>

      {request.status === 'error' ? (
        <ErrorState
          message="Local Detection API is unavailable, the record was not found, or its response is invalid. No sample data substituted."
          onRetry={request.retry}
        />
      ) : !d ? (
        <LoadingState message="Loading local Detection..." />
      ) : (
        <>
          <section className="glass-card space-y-1.5 p-6">
            <Field label="Detection ID"><span className="font-mono">{d.detection_id}</span></Field>
            <Field label="Rule">
              <span className="font-mono">{d.rule_id}{d.rule_version && ` v${d.rule_version}`}</span>
            </Field>
            <Field label="Detected"><Timestamp value={d.detected_at} /></Field>
            <Field label="Assessment">{formatLabel(d.assessment)}</Field>
            <Field label="Confidence"><Confidence value={d.confidence} /></Field>
            <p className="pt-2 text-[11px] text-slate-500">
              Assessments are separate judgments. Confirmed Activity on one detection does not confirm the
              whole incident.
            </p>
          </section>

          <section className="glass-card p-6">
            <h3 className="mb-3 text-base font-semibold text-white">Related Events ({d.event_ids.length})</h3>
            <ul className="space-y-2 text-sm">
              {d.event_ids.map((id) => (
                <li key={id}>
                  <Link
                    to={eventLink(id, LOCAL)}
                    className="flex items-center justify-between gap-3 rounded-lg border border-white/10 p-3 transition hover:bg-white/[0.06]"
                  >
                    <span className="break-all font-mono text-xs text-slate-200">{id}</span>
                    <span className="text-xs text-slate-500">View event →</span>
                  </Link>
                </li>
              ))}
            </ul>
            <p className="mt-3 text-[11px] text-slate-500">
              Every referenced event is listed. None of them is treated as the only evidence.
            </p>
          </section>

          <section className="glass-card p-6">
            <h3 className="mb-2 text-base font-semibold text-white">Detection Basis</h3>
            {display.status === 'error' ? <ErrorState message="Controlled detection basis unavailable." onRetry={display.retry} />
              : display.status !== 'success' ? <LoadingState message="Loading detection basis..." />
              : <div data-testid="controlled-detection-basis" className="space-y-2 text-xs text-slate-300">
                  <p>{basisLabels[display.data.basis_code] ?? 'No recognized display basis for this stored finding.'}</p>
                  {display.data.basis_code === 'recon' && <p>Distinct ports: {display.data.unique_dst_port_count} · Observed span: {display.data.observed_span_seconds}s · Window: {display.data.time_window_seconds}s</p>}
                  <p className="text-slate-500">Controlled summary of stored results; not independent verification. Original free text and matched values remain hidden.</p>
                </div>}
          </section>
        </>
      )}
    </div>
  );
}
