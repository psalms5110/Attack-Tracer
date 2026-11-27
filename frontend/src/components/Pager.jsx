import React from 'react';

// Previous / Next for a contract page ({ total, limit, offset }).
export default function Pager({ page, onChange, noun = 'records' }) {
  if (!page) return null;
  const { total, limit, offset, items } = page;
  const start = items.length ? offset + 1 : 0;
  const end = offset + items.length;
  const hasPrevious = offset > 0;
  const hasNext = items.length > 0 && end < total;

  return (
    <div className="mt-3 flex flex-wrap items-center justify-between gap-3 px-3 text-xs text-slate-400">
      <span>
        Showing {start}–{end} of {total} {noun}
      </span>
      <div className="flex gap-2">
        <button
          type="button"
          disabled={!hasPrevious}
          onClick={() => onChange(Math.max(0, offset - limit))}
          className="rounded-md border border-white/15 px-3 py-1.5 text-slate-200 disabled:cursor-not-allowed disabled:opacity-40"
        >
          Previous
        </button>
        <button
          type="button"
          disabled={!hasNext}
          onClick={() => onChange(offset + limit)}
          className="rounded-md border border-white/15 px-3 py-1.5 text-slate-200 disabled:cursor-not-allowed disabled:opacity-40"
        >
          Next
        </button>
      </div>
    </div>
  );
}
