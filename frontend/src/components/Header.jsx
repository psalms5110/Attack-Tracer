import React from 'react';
import { useLocation } from 'react-router-dom';

export default function Header() {
  const { pathname, search } = useLocation();
  const params = new URLSearchParams(search);
  const localDetail = (pathname.startsWith('/events/') || pathname.startsWith('/incidents/'))
    && params.get('source') === 'local';
  return (
    <header className="mx-8 mt-4 flex h-16 items-center rounded-2xl border border-white/10 bg-white/[0.04] px-6 text-white backdrop-blur-xl">
      <div className="text-sm font-semibold text-slate-400">
        Data Mode:{' '}
        <span className={localDetail ? 'font-normal text-sky-300' : 'font-normal text-amber-300'}>
          {localDetail ? '● Local API (read-only)' : '● Mock Data (Sample)'}
        </span>
      </div>
    </header>
  );
}