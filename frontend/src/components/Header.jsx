import React from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { LOCAL, SAMPLE, modeFromSearch, modeSwitchTarget } from '../utils/dataMode';

// One data-mode indicator and switch for every page. Switching from a detail
// page goes to its list, because sample and local records do not share IDs.
export default function Header() {
  const { pathname, search } = useLocation();
  const navigate = useNavigate();
  const mode = modeFromSearch(search);
  const local = mode === LOCAL;

  const option = (value, label) => (
    <button
      type="button"
      aria-pressed={mode === value}
      onClick={() => mode !== value && navigate(modeSwitchTarget(pathname, value))}
      className={`rounded-md px-2.5 py-1 text-xs transition ${
        mode === value
          ? value === LOCAL
            ? 'bg-sky-500/20 text-sky-200'
            : 'bg-amber-400/15 text-amber-200'
          : 'text-slate-400 hover:text-white'
      }`}
    >
      {label}
    </button>
  );

  return (
    <header className="mx-8 mt-4 flex h-16 items-center justify-between gap-4 rounded-2xl border border-white/10 bg-white/[0.04] px-6 text-white backdrop-blur-xl">
      <div className="flex min-w-0 items-center gap-4">
        <span className="hidden whitespace-nowrap font-bold text-white neon-text md:inline">Attack Trace Platform</span>
        <div className="truncate text-sm font-semibold text-slate-400">
          Data Mode:{' '}
          <span className={local ? 'font-normal text-sky-300' : 'font-normal text-amber-300'}>
            {local ? '● Local API (read-only)' : '● Mock Data (Sample)'}
          </span>
        </div>
      </div>
      <div className="flex shrink-0 items-center gap-1 rounded-lg border border-white/10 bg-black/20 p-1" role="group" aria-label="Data mode">
        {option(SAMPLE, 'Sample')}
        {option(LOCAL, 'Local API')}
      </div>
    </header>
  );
}
