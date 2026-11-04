import React from 'react';

export default function Header() {
  return (
    <header className="mx-8 mt-4 flex h-16 items-center rounded-2xl border border-white/10 bg-white/[0.04] px-6 text-white backdrop-blur-xl">
      <div className="text-sm font-semibold text-slate-400">
        Data Mode:{' '}
        <span className="font-normal text-amber-300">● Mock Data (Sample)</span>
      </div>
    </header>
  );
}