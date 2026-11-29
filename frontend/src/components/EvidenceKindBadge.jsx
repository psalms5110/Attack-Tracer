import React from 'react';
import { normalizeEvidenceKind } from '../utils/evidenceKind';

const kinds = {
  observed: {
    label: 'Observed',
    title: 'Directly observed in logs',
    style: 'border-solid border-emerald-400/40 bg-emerald-500/10 text-emerald-300',
  },
  inferred: {
    label: 'Inferred',
    title: 'Reconstructed by correlation',
    style: 'border-dashed border-violet-400/60 bg-violet-500/10 text-violet-300',
  },
};

const unknown = {
  label: 'Unknown',
  title: 'Evidence kind not provided',
  style: 'border-solid border-white/15 bg-white/5 text-slate-400',
};

export default function EvidenceKindBadge({ kind }) {
  // normalizeEvidenceKind only returns contract values, so inherited keys
  // such as "constructor" can never select a style.
  const meta = kinds[normalizeEvidenceKind(kind)] ?? unknown;
  return (
    <span title={meta.title} className={`rounded-md border px-2 py-0.5 text-xs font-medium ${meta.style}`}>
      {meta.label}
    </span>
  );
}
