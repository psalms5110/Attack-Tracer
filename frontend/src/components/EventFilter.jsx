import React, { useState } from 'react';
import { formatLabel } from '../utils/formatLabel';

const SOURCE_TYPES = ['nginx', 'suricata', 'auditd'];

const EMPTY = { source_type: '', from: '', to: '', src_ip: '' };

const toUtcIso = (v) => (v ? (v.length === 16 ? `${v}:00Z` : `${v}Z`) : '');

const inputClass =
  'w-full rounded-lg border border-white/10 bg-black/30 px-3 py-2 text-xs text-slate-200 outline-none transition placeholder:text-slate-600 focus:border-blue-400/50 [color-scheme:dark]';

function Label({ children }) {
  return <span className="mb-1 block text-[10px] uppercase tracking-wider text-slate-500">{children}</span>;
}

export default function EventFilter({ onApply, onReset, initialSourceType = '' }) {
  // Initial value only (e.g. from a Dashboard chart link); the user can still change it.
  const [form, setForm] = useState({ ...EMPTY, source_type: initialSourceType });
  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target.value }));

  const submit = (e) => {
    e.preventDefault();
    onApply?.({
      source_type: form.source_type,
      from: toUtcIso(form.from),
      to: toUtcIso(form.to),
      src_ip: form.src_ip,
    });
  };

  const reset = () => {
    setForm(EMPTY);
    onReset?.();
  };

  return (
    <form onSubmit={submit} className="space-y-3">
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <label>
          <Label>Source Type</Label>
          <select value={form.source_type} onChange={set('source_type')} className={inputClass}>
            <option value="">All</option>
            {SOURCE_TYPES.map((t) => (
              <option key={t} value={t}>
                {formatLabel(t)}
              </option>
            ))}
          </select>
        </label>

        <label>
          <Label>From (UTC)</Label>
          <input type="datetime-local" value={form.from} onChange={set('from')} className={inputClass} />
        </label>

        <label>
          <Label>To (UTC)</Label>
          <input type="datetime-local" value={form.to} onChange={set('to')} className={inputClass} />
        </label>

        <label>
          <Label>Source IP</Label>
          <input
            type="text"
            value={form.src_ip}
            onChange={set('src_ip')}
            placeholder="192.0.2.10"
            className={`${inputClass} font-mono`}
          />
        </label>
      </div>

      <div className="flex items-center gap-2">
        <button
          type="submit"
          className="rounded-lg border border-blue-400/40 bg-blue-500/20 px-3 py-1.5 text-xs font-medium text-white transition hover:bg-blue-500/30"
        >
          Apply
        </button>
        <button
          type="button"
          onClick={reset}
          className="rounded-lg border border-white/10 bg-white/5 px-3 py-1.5 text-xs font-medium text-slate-300 transition hover:bg-white/10"
        >
          Reset
        </button>
      </div>
    </form>
  );
}