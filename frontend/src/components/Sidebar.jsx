import React, { useState } from 'react';

const menus = [
  { id: 'dashboard', label: 'Dashboard', desc: 'Summary overview' },
  { id: 'incidents', label: 'Incidents', desc: 'Reconstructed incidents' },
  { id: 'detections', label: 'Detections', desc: 'Rule-based findings' },
  { id: 'events', label: 'Events', desc: 'Normalized events' },
];

export default function Sidebar() {
  const [active, setActive] = useState('dashboard');

  return (
    <aside className="glass-card flex w-64 flex-col text-slate-300">
      {/* Logo */}
      <div className="flex h-16 items-center border-b border-white/10 px-6 text-lg font-bold text-white neon-text">
        Attack Trace Platform
      </div>

      {/* Menu */}
      <nav className="flex-1 space-y-2 px-4 py-6 text-sm">
        {menus.map((m) => (
          <a
            key={m.id}
            href={`#${m.id}`}
            onClick={() => setActive(m.id)}
            className={
              active === m.id
                ? 'block rounded-xl border border-blue-400/40 bg-gradient-to-r from-blue-500/30 to-blue-500/5 px-4 py-2.5 text-white shadow-[0_0_20px_rgba(59,130,246,0.35)]'
                : 'block rounded-xl px-4 py-2.5 text-slate-400 transition hover:bg-white/5 hover:text-white'
            }
          >
            <div className="font-medium">{m.label}</div>
            <div className="text-xs text-slate-400">{m.desc}</div>
          </a>
        ))}
      </nav>

      {/* Footer */}
      <div className="border-t border-white/10 p-4 text-xs text-slate-500">
        Capstone Design · Team Sec
      </div>
    </aside>
  );
}