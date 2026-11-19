import React from 'react';

// Incident status from the contract. `candidate` is a review candidate, not a
// confirmed incident, so no status uses alarming colors or "confirmed" wording.
const STATUS = {
  candidate: { label: 'Candidate', hint: 'Not a confirmed incident', style: 'border-violet-400/30 bg-violet-500/10 text-violet-300' },
  under_review: { label: 'Under Review', hint: 'Being reviewed', style: 'border-sky-400/30 bg-sky-500/10 text-sky-300' },
  closed: { label: 'Closed', hint: 'Review closed', style: 'border-white/15 bg-white/5 text-slate-400' },
};

const UNKNOWN = { label: 'Unknown', hint: 'Status not provided', style: 'border-white/15 bg-white/5 text-slate-500' };

export default function StatusBadge({ status }) {
  const key = typeof status === 'string' ? status.trim().toLowerCase() : null;
  const s = key !== null && Object.hasOwn(STATUS, key) ? STATUS[key] : UNKNOWN;
  return (
    <span
      className={`rounded-md border px-2 py-0.5 text-xs font-medium ${s.style}`}
      title={`Status: ${s.label} (${s.hint})`}
    >
      {s.label}
    </span>
  );
}
