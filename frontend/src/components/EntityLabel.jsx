import React from 'react';

const typeMeta = {
  ip: { tag: 'IP', style: 'border-cyan-400/30 bg-cyan-500/10 text-cyan-300' },
  host: { tag: 'HOST', style: 'border-indigo-400/30 bg-indigo-500/10 text-indigo-300' },
  user: { tag: 'USER', style: 'border-emerald-400/30 bg-emerald-500/10 text-emerald-300' },
  process: { tag: 'PROC', style: 'border-slate-400/30 bg-slate-500/10 text-slate-300' },
  service: { tag: 'SVC', style: 'border-fuchsia-400/30 bg-fuchsia-500/10 text-fuchsia-300' },
};

const fallbackStyle = 'border-white/15 bg-white/5 text-slate-300';

function getMeta(type) {
  if (typeMeta[type]) return typeMeta[type];
  const tag = typeof type === 'string' && type ? type.toUpperCase().slice(0, 6) : 'ENTITY';
  return { tag, style: fallbackStyle };
}

export default function EntityLabel({ type, value, port }) {
  const meta = getMeta(type);
  const missing = value === null || value === undefined || value === '';
  const hasPort = port !== null && port !== undefined && port !== '';

  return (
    <span className="inline-flex items-center gap-1.5 text-xs">
      <span className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold tracking-wider ${meta.style}`}>
        {meta.tag}
      </span>
      {missing ? (
        <span className="italic text-slate-500">Unknown</span>
      ) : (
        <span className="font-mono text-slate-200">{value}</span>
      )}
      {hasPort && <span className="font-mono text-slate-500">:{port}</span>}
    </span>
  );
}