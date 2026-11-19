// Severity v0.1.0: all five contract values get an explicit visual treatment.
// Unknown/null values remain neutral; a missing severity must never look critical.
const severityStyle = {
  critical: 'border-rose-300/70 bg-rose-600/30 text-rose-100 shadow-[0_0_14px_rgba(225,29,72,0.40)]',
  high: 'border-red-400/40 bg-red-500/15 text-red-300 shadow-[0_0_12px_rgba(239,68,68,0.25)]',
  medium: 'border-amber-400/40 bg-amber-500/15 text-amber-300',
  low: 'border-sky-400/30 bg-sky-500/10 text-sky-300',
  informational: 'border-slate-400/25 bg-slate-400/10 text-slate-300',
};

const severityBar = {
  critical: 'bg-rose-300 shadow-[0_0_12px_rgba(244,63,94,0.95)]',
  high: 'bg-red-400 shadow-[0_0_10px_rgba(248,113,113,0.8)]',
  medium: 'bg-amber-400',
  low: 'bg-sky-400',
  informational: 'bg-slate-400',
};

const severityRow = {
  critical: 'border-rose-400/45 bg-rose-500/[0.12]',
  high: 'border-red-400/25 bg-red-500/[0.07]',
  medium: 'border-white/10 bg-black/20',
  low: 'border-white/10 bg-black/20',
  informational: 'border-slate-400/15 bg-slate-400/[0.04]',
};

const unknownSeverityStyle = 'border-white/15 bg-white/5 text-slate-400';
const unknownBar = 'bg-slate-500';
const unknownRow = 'border-white/10 bg-black/20';

const normalize = (level) =>
  typeof level === 'string' ? level.trim().toLowerCase() : null;

// Use own keys only: unexpected API values such as "constructor" must not
// resolve inherited Object.prototype properties into CSS class names.
const pick = (table, level, fallback) => {
  const key = normalize(level);
  return key !== null && Object.hasOwn(table, key) ? table[key] : fallback;
};

export const getSeverityStyle = (level) =>
  pick(severityStyle, level, unknownSeverityStyle);
export const getSeverityBar = (level) =>
  pick(severityBar, level, unknownBar);
export const getSeverityRow = (level) =>
  pick(severityRow, level, unknownRow);

// Ordered from most to least severe. Single source for filters and legends
// so screens never keep their own copy of the level list.
export const SEVERITY_LEVELS = Object.freeze([
  'critical',
  'high',
  'medium',
  'low',
  'informational',
]);

// Label follows the same allowlist as the styles, so an unknown value
// never shows a made-up level name on a neutral badge.
export const getSeverityLabel = (level) => {
  const key = normalize(level);
  return key !== null && Object.hasOwn(severityStyle, key)
    ? key.charAt(0).toUpperCase() + key.slice(1)
    : 'Unknown';
};