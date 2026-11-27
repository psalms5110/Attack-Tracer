import React from 'react';
import { NavLink } from 'react-router-dom';
import { useDataMode } from '../hooks/useDataMode';
import { withMode } from '../utils/dataMode';

const menus = [
  { to: '/', label: 'Dashboard', desc: 'Summary overview', end: true },
  { to: '/incidents', label: 'Incidents', desc: 'Reconstructed incidents' },
  { to: '/detections', label: 'Detections', desc: 'Rule-based findings' },
  { to: '/events', label: 'Events', desc: 'Normalized events' },
];

const activeClass =
  'block rounded-xl border border-blue-400/40 bg-gradient-to-r from-blue-500/30 to-blue-500/5 px-4 py-2.5 text-white shadow-[0_0_20px_rgba(59,130,246,0.35)]';
const idleClass =
  'block rounded-xl px-4 py-2.5 text-slate-400 transition hover:bg-white/5 hover:text-white';

export default function Sidebar() {
  // Menu links keep the current data mode.
  const mode = useDataMode();
  return (
    <aside className="glass-card flex w-64 flex-col text-slate-300">
      {/* Logo */}
      <div className="flex h-16 items-center border-b border-white/10 px-6 text-lg font-bold text-white neon-text">
        Attack Trace Platform
      </div>

      {/* Menu: active state follows the URL, so detail pages keep their menu highlighted */}
      <nav className="flex-1 space-y-2 px-4 py-6 text-sm">
        {menus.map((m) => (
          <NavLink
            key={m.to}
            to={withMode(m.to, mode)}
            end={m.end}
            className={({ isActive }) => (isActive ? activeClass : idleClass)}
          >
            <div className="font-medium">{m.label}</div>
            <div className="text-xs text-slate-400">{m.desc}</div>
          </NavLink>
        ))}
      </nav>

      {/* Footer */}
      <div className="border-t border-white/10 p-4 text-xs text-slate-500">
        Capstone Design · Team Sec
      </div>
    </aside>
  );
}
