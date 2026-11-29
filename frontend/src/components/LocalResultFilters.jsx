import React from 'react';
import { useSearchParams } from 'react-router-dom';
import { filterDefinitions, filterLabel, readResultFilters } from '../utils/resultFilters';

// URL is the filter state. Changing a filter remounts the page at offset 0.
// Invalid URL filters fail closed rather than silently requesting all records.
export default function LocalResultFilters({ collection, children }) {
  const [params, setParams] = useSearchParams();
  let filters;
  try { filters = readResultFilters(collection, params); }
  catch { filters = null; }
  const definitions = filterDefinitions(collection);
  const reset = () => {
    const next = new URLSearchParams(params);
    for (const { key } of definitions) next.delete(key);
    setParams(next);
  };
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end gap-3 border-b border-white/10 pb-4">
        {definitions.map(({ key, label, values }) => (
          <label key={key} className="space-y-1 text-xs text-slate-300">
            <span className="block">{label} filter</span>
            <select aria-label={label + ' filter'} value={filters?.[key] ?? ''}
              onChange={event => {
                const next = new URLSearchParams(params);
                if (event.target.value) next.set(key, event.target.value);
                else next.delete(key);
                setParams(next);
              }}
              className="rounded border border-white/15 bg-slate-900 p-2">
              <option value="">All</option>
              {values.map(value => <option key={value} value={value}>{filterLabel(key, value)}</option>)}
            </select>
          </label>
        ))}
        <button type="button" onClick={reset} className="rounded border border-white/15 px-3 py-2 text-xs">
          Clear filters
        </button>
      </div>
      {filters === null
        ? <p role="alert" className="text-sm text-red-300">Invalid filters. Clear or correct the filters to continue.</p>
        : children(filters, JSON.stringify(filters))}
    </div>
  );
}
