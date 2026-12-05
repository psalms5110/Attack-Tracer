import React from 'react';
import { NavLink } from 'react-router-dom';
import { GaugeIcon, ScrollIcon, ShieldWarningIcon, SirenIcon } from '@phosphor-icons/react';
import { useDataMode } from '../hooks/useDataMode';
import { withMode } from '../utils/dataMode';

const menus = [
  { to: '/', label: 'Dashboard', desc: 'Summary overview', Icon: GaugeIcon, end: true },
  { to: '/incidents', label: 'Incidents', desc: 'Reconstructed incidents', Icon: SirenIcon },
  { to: '/detections', label: 'Detections', desc: 'Rule-based findings', Icon: ShieldWarningIcon },
  { to: '/events', label: 'Events', desc: 'Normalized events', Icon: ScrollIcon },
];

const linkBase = 'flex items-center gap-3 rounded-xl px-3 py-2.5 transition';
const activeClass = `${linkBase} border border-blue-400/40 bg-gradient-to-r from-blue-500/30 to-blue-500/5 text-white shadow-[0_0_20px_rgba(59,130,246,0.35)]`;
const idleClass = `${linkBase} border border-transparent text-slate-400 hover:bg-white/5 hover:text-white`;

// Text that only shows while the rail is expanded (mouse hover or keyboard focus).
// It stays in the DOM, so link names remain readable by screen readers and tests.
const revealClass =
  'min-w-0 whitespace-nowrap opacity-0 transition-opacity duration-150 group-hover:opacity-100 group-focus-within:opacity-100';

// Icon rail on the left. Hovering it (or tabbing into it) slides it open over
// the page to show menu names; moving away folds it back to icons only.
export default function Sidebar() {
  // Menu links keep the current data mode.
  const mode = useDataMode();

  return (
    // The wrapper is fixed; .glass-card sets position: relative, so it cannot be fixed itself.
    // Opaque backing sits on the wrapper because .glass-card paints its own translucent background.
    <div className="group fixed inset-y-4 left-4 z-50 w-[4.5rem] rounded-[20px] bg-[#060a18]/95 shadow-[8px_0_32px_rgba(0,0,0,0.5)] transition-[width] duration-200 ease-out hover:w-64 focus-within:w-64">
      <aside aria-label="Main navigation" className="glass-card flex h-full w-full flex-col overflow-hidden text-slate-300">
        {/* Logo */}
        <div className="flex h-16 shrink-0 items-center gap-3 border-b border-white/10 px-4">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-blue-400/30 text-sm font-bold text-white neon-text">
            AT
          </span>
          <span className={`${revealClass} text-base font-bold text-white neon-text`}>Attack Trace Platform</span>
        </div>

        {/* Menu: active state follows the URL, so detail pages keep their menu highlighted */}
        <nav className="flex-1 space-y-2 px-2 py-6 text-sm">
          {menus.map((m) => (
            <NavLink
              key={m.to}
              to={withMode(m.to, mode)}
              end={m.end}
              title={m.label}
              className={({ isActive }) => (isActive ? activeClass : idleClass)}
            >
              {/* Icon follows the link text color: gray when idle, white when active */}
              <m.Icon size={24} weight="duotone" className="shrink-0" aria-hidden="true" />
              <div className={revealClass}>
                <div className="font-medium">{m.label}</div>
                <div className="text-xs text-slate-400">{m.desc}</div>
              </div>
            </NavLink>
          ))}
        </nav>

        {/* Footer */}
        <div className={`${revealClass} border-t border-white/10 p-4 text-xs text-slate-500`}>
          Capstone Design · Team Sec
        </div>
      </aside>
    </div>
  );
}