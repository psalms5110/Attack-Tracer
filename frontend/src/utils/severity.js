// Severity 스타일. 계약 값은 소문자("medium")라서 대소문자 상관없이 찾아요.
const severityStyle = {
  high: 'border-red-400/40 bg-red-500/15 text-red-300 shadow-[0_0_12px_rgba(239,68,68,0.25)]',
  medium: 'border-amber-400/40 bg-amber-500/15 text-amber-300',
  low: 'border-sky-400/30 bg-sky-500/10 text-sky-300',
};

const severityBar = {
  high: 'bg-red-400 shadow-[0_0_10px_rgba(248,113,113,0.8)]',
  medium: 'bg-amber-400',
  low: 'bg-sky-400',
};

const severityRow = {
  high: 'border-red-400/25 bg-red-500/[0.07]',
  medium: 'border-white/10 bg-black/20',
  low: 'border-white/10 bg-black/20',
};

const unknownSeverityStyle = 'border-white/15 bg-white/5 text-slate-400';
const unknownBar = 'bg-slate-500';
const unknownRow = 'border-white/10 bg-black/20';

const normalize = (level) => (typeof level === 'string' ? level.toLowerCase() : null);

export const getSeverityStyle = (level) => severityStyle[normalize(level)] ?? unknownSeverityStyle;
export const getSeverityBar = (level) => severityBar[normalize(level)] ?? unknownBar;
export const getSeverityRow = (level) => severityRow[normalize(level)] ?? unknownRow;