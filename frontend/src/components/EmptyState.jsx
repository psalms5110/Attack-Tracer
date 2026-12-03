import React from 'react';

export default function EmptyState({ message = 'No data found.', hint }) {
  return (
    <div role="status" className="flex flex-col items-center justify-center gap-1 rounded-xl border border-dashed border-white/15 py-10 text-center">
      <p className="text-sm text-slate-300">{message}</p>
      {hint && <p className="text-xs text-slate-500">{hint}</p>}
    </div>
  );
}