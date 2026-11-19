import React, { useState } from 'react';
import EntityLabel from './EntityLabel';
import Timestamp from './Timestamp';
import { formatLabel } from '../utils/formatLabel';
import { buildEvidenceView, toDisplayText } from '../utils/evidenceView';

function Section({ title, children }) {
  return (
    <section className="space-y-2">
      <h4 className="text-[11px] font-medium uppercase tracking-wider text-slate-500">{title}</h4>
      {children}
    </section>
  );
}

function Field({ label, children }) {
  return (
    <div className="flex items-start gap-3 text-xs">
      <div className="w-28 shrink-0 text-slate-500">{label}</div>
      <div className="min-w-0 break-all text-slate-200">{children}</div>
    </div>
  );
}

const Unknown = () => <span className="italic text-slate-500">Unknown</span>;
const show = (value) => toDisplayText(value) ?? <Unknown />;

export default function EvidencePanel({ event, detection }) {
  const [view, setView] = useState('structured');

  // Mask everything once. Below this line, render only from `evidence`,
  // never from the raw `event` / `detection` props.
  const evidence = buildEvidenceView(event, detection);
  if (!evidence) return null;

  const { event: e, http, rawRef, sourceFields, matchedFields, rawText, rawEntries } = evidence;
  const d = evidence.detection;

  return (
    <div className="space-y-5 text-left">
      {/* 1. Evidence Summary */}
      <Section title="Evidence Summary">
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs">
          <span className="font-mono text-slate-200">{show(e.event_id)}</span>
          <span className="text-slate-400">
            <Timestamp value={e.timestamp} />
          </span>
          <span className="text-slate-400">
            {formatLabel(e.event_category) ?? 'Unknown'} / {formatLabel(e.event_action) ?? 'Unknown'}
          </span>
        </div>
      </Section>

      {/* 2. Log Source */}
      <Section title="Log Source">
        <div className="space-y-1.5">
          <Field label="Source Type">{show(formatLabel(e.source_type))}</Field>
          {rawRef ? (
            <>
              <Field label="Source ID">
                <span className="font-mono">{show(rawRef.source_id)}</span>
              </Field>
              <Field label="Record Locator">
                <span className="font-mono">{show(rawRef.record_locator)}</span>
              </Field>
            </>
          ) : (
            <Field label="Raw Reference">
              <span className="italic text-slate-500">Not provided</span>
            </Field>
          )}
        </div>
      </Section>

      {/* 3. Event Fields (normalized) */}
      <Section title="Event Fields">
        <div className="space-y-1.5">
          <Field label="Source">
            <EntityLabel type="ip" value={e.src_ip} port={e.src_port} />
          </Field>
          <Field label="Destination">
            <EntityLabel type="ip" value={e.dst_ip} port={e.dst_port} />
          </Field>
          <Field label="Host">
            <EntityLabel type="host" value={e.host} />
          </Field>
          <Field label="User">
            <EntityLabel type="user" value={e.user} />
          </Field>
          <Field label="Process">
            <EntityLabel type="process" value={e.process} />
          </Field>
          {http && (
            <>
              <Field label="HTTP Method">
                <span className="font-mono">{show(http.method)}</span>
              </Field>
              <Field label="URL Path">
                <span className="font-mono">{show(http.url_path)}</span>
              </Field>
              <Field label="Status Code">
                <span className="font-mono text-slate-400">{show(http.status_code)}</span>
              </Field>
            </>
          )}
          {sourceFields.map(([k, v]) => (
            <Field key={k} label={k}>
              <span className="font-mono">{show(v)}</span>
            </Field>
          ))}
        </div>
      </Section>

      {/* 4. Detection Basis */}
      {d && (
        <Section title="Detection Basis">
          <div className="space-y-1.5">
            <Field label="Rule">
              <span className="font-mono">
                {show(d.rule_id)} {d.rule_version && `v${d.rule_version}`}
              </span>
            </Field>
            <Field label="Reason">{show(d.reason)}</Field>
            {matchedFields.map(([k, v]) => (
              <Field key={k} label="Matched Field">
                <span className="font-mono text-slate-400">{k}</span>
                <span className="mx-1.5 text-slate-600">=</span>
                <span className="font-mono">{show(v)}</span>
              </Field>
            ))}
          </div>
        </Section>
      )}

      {/* 5. Raw Event */}
      <Section title="Raw Event">
        {rawText === null ? (
          <div className="rounded-lg border border-dashed border-white/15 p-4 text-xs leading-relaxed">
            <p className="text-slate-300">Raw event is not included in this evidence record.</p>
            <p className="mt-1 text-slate-500">
              The fields above are normalized values. The API does not state why the raw event is unavailable.
            </p>
          </div>
        ) : (
          <div className="space-y-2">
            <div className="flex gap-2">
              {['structured', 'raw'].map((v) => (
                <button
                  key={v}
                  onClick={() => setView(v)}
                  className={`rounded-md border px-2.5 py-1 text-xs transition ${
                    view === v
                      ? 'border-blue-400/40 bg-blue-500/20 text-white'
                      : 'border-white/10 bg-white/5 text-slate-400 hover:bg-white/10'
                  }`}
                >
                  {v === 'structured' ? 'Structured' : 'Raw'}
                </button>
              ))}
            </div>
            {view === 'structured' && rawEntries ? (
              <div className="space-y-1.5">
                {rawEntries.map(([k, v]) => (
                  <Field key={k} label={k}>
                    <span className="font-mono">{show(v)}</span>
                  </Field>
                ))}
              </div>
            ) : (
              <pre className="max-h-64 overflow-auto rounded-lg border border-white/10 bg-black/30 p-3 font-mono text-xs text-slate-300">
                {rawText}
              </pre>
            )}
            <p className="text-[11px] text-slate-500">Sensitive values are masked for display.</p>
          </div>
        )}
      </Section>
    </div>
  );
}