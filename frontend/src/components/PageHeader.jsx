import React from 'react';
import { Link } from 'react-router-dom';

export default function PageHeader({ title, description, backTo, backLabel, children }) {
  return (
    <div className="border-b border-white/10 pb-4">
      {backTo && (
        <Link to={backTo} className="mb-2 inline-block text-xs text-slate-400 hover:text-white">
          ← {backLabel}
        </Link>
      )}
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="break-all text-2xl font-bold tracking-tight text-white">{title}</h1>
        <span className="rounded-md border border-amber-400/40 bg-amber-400/10 px-2 py-0.5 text-xs text-amber-300">
          Sample Data
        </span>
        {children}
      </div>
      {description && <p className="mt-1 text-sm text-slate-400">{description}</p>}
    </div>
  );
}
