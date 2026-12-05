import React from 'react';
import { Link } from 'react-router-dom';
import { CaretDownIcon, CaretRightIcon } from '@phosphor-icons/react';

// Dashboard summary drawn as the platform's processing flow:
// Events -> Detections -> Incidents. Every number and breakdown is passed in
// from stored data; nothing here computes trends, scores or new relationships.
//
// stage: {
//   key, label, value, to, Icon,
//   details: [{ label, value }],            // optional breakdown chips
//   status: 'success' | 'loading' | 'error', // default 'success' (sample data)
//   onRetry, testId,                         // Local API only
// }
// links: text for the arrows between stages (one fewer than stages)
// Stage descriptions live in the sidebar, so cards show only the name.

// Neutral blues only: green, violet, amber and red already mean
// Observed, Inferred, Sample mode and severity elsewhere in the UI.
const SEGMENT_COLORS = ['bg-sky-400/70', 'bg-blue-500/70', 'bg-cyan-300/60', 'bg-indigo-300/50', 'bg-slate-400/50'];

export default function AnalysisPipeline({ stages, links = [], note }) {
  return (
    <section className="glass-card p-5" aria-label="Analysis pipeline">
      <div className="flex flex-col items-stretch gap-2 md:flex-row md:items-stretch">
        {stages.map((s, index) => (
          <React.Fragment key={s.key}>
            {index > 0 && <Connector label={links[index - 1]} />}
            <StageCard stage={s} />
          </React.Fragment>
        ))}
      </div>
      {note && <p className="mt-4 text-xs text-slate-500">{note}</p>}
    </section>
  );
}

// Shown on its own line under the stage name: a long word next to the name
// in the narrow card would overlap it.
function StageStatus({ status }) {
  if (status === 'error') return <div className="mt-3 text-sm font-medium text-red-300">Unavailable</div>;
  return <div className="mt-3 text-sm text-slate-500">Loading…</div>;
}

function StageCard({ stage }) {
  const { label, value, to, Icon, details = [], status = 'success', onRetry, testId } = stage;
  const ok = status === 'success';
  const sum = details.reduce((acc, d) => acc + (Number.isSafeInteger(d.value) ? d.value : 0), 0);
  // The ratio bar is drawn only when the parts add up to the shown total,
  // the same rule the Log Source chart uses.
  const showBar = ok && value > 0 && sum === value;

  return (
    <div
      data-testid={testId}
      className="min-w-0 flex-1 rounded-2xl border border-white/10 bg-white/[0.03] transition hover:border-blue-400/40 hover:bg-blue-500/[0.06] hover:shadow-[0_0_24px_rgba(59,130,246,0.25)]"
    >
      <Link to={to} className="group block p-4">
        <div className="flex items-center gap-3">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-white/10 bg-white/5 text-slate-300 transition group-hover:text-white">
            <Icon size={22} weight="duotone" aria-hidden="true" />
          </span>
          <div className="min-w-0 text-xs font-medium uppercase tracking-wide text-slate-400">{label}</div>
          {ok && <div className="ml-auto text-3xl font-bold tabular-nums text-white">{value}</div>}
        </div>
        {!ok && <StageStatus status={status} />}

        {showBar && (
          <div className="mt-4 flex h-1.5 overflow-hidden rounded-full bg-white/5" aria-hidden="true">
            {details.map((d, i) =>
              d.value > 0 ? (
                <span
                  key={d.label}
                  className={SEGMENT_COLORS[i % SEGMENT_COLORS.length]}
                  style={{ width: (d.value / sum) * 100 + '%' }}
                />
              ) : null,
            )}
          </div>
        )}

        {ok && details.length > 0 && (
          <ul className="mt-3 flex flex-wrap gap-1.5">
            {details.map((d, i) => (
              <li
                key={d.label}
                className="flex items-center gap-1.5 rounded-md border border-white/10 bg-black/20 px-2 py-0.5 text-[11px] text-slate-400"
              >
                {showBar && (
                  <span className={`h-1.5 w-1.5 rounded-full ${SEGMENT_COLORS[i % SEGMENT_COLORS.length]}`} aria-hidden="true" />
                )}
                {d.label} <span className="tabular-nums text-slate-200">{d.value}</span>
              </li>
            ))}
          </ul>
        )}
      </Link>

      {/* Kept outside the link: a button inside a link is invalid and not keyboard-safe */}
      {status === 'error' && onRetry && (
        <div className="px-4 pb-4">
          <button
            type="button"
            onClick={onRetry}
            className="rounded-md border border-white/15 bg-white/5 px-2.5 py-1 text-xs text-slate-200 hover:bg-white/10"
          >
            Try again
          </button>
        </div>
      )}
    </div>
  );
}

// Arrow between stages: sideways from medium widths, downwards when stacked.
function Connector({ label }) {
  return (
    <div className="flex shrink-0 items-center justify-center gap-1 text-slate-500 md:w-20 md:flex-col" aria-hidden="true">
      <CaretRightIcon size={20} weight="bold" className="hidden md:block" />
      <CaretDownIcon size={20} weight="bold" className="md:hidden" />
      {label && <span className="text-center text-[10px] uppercase tracking-wider">{label}</span>}
    </div>
  );
}