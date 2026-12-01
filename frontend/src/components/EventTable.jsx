import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import EntityLabel from './EntityLabel';
import Timestamp from './Timestamp';
import EmptyState from './EmptyState';
import { formatLabel } from '../utils/formatLabel';
import { maskSensitive } from '../utils/maskSensitive';
import { eventPath, localEventPath } from '../utils/routes';

const NA = <span className="text-slate-600">—</span>;

function HttpCell({ http }) {
  if (!http) return NA;
  const { method, url_path: path, status_code: status } = http;
  const safePath = maskSensitive(path);
  return (
    <div className="flex flex-wrap items-center gap-1.5 font-mono text-xs">
      {method && (
        <span className="rounded border border-white/10 bg-white/5 px-1.5 py-0.5 text-slate-300">
          {method}
        </span>
      )}
      <span className="max-w-[220px] truncate text-slate-300" title={safePath ?? ''}>
        {safePath ?? '—'}
      </span>
      {status !== null && status !== undefined && <span className="text-slate-500">{status}</span>}
    </div>
  );
}

export default function EventTable({ items = [], total = 0, offset = 0, detailSource = 'sample' }) {
  const navigate = useNavigate();

  if (items.length === 0) {
    return <EmptyState message="No events found." />;
  }

  const start = offset + 1;
  const end = offset + items.length;

  return (
    <div>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[900px] text-left text-sm">
          <thead>
            <tr className="border-b border-white/10 text-[11px] uppercase tracking-wider text-slate-500">
              <th className="px-3 py-2 font-medium">Time</th>
              <th className="px-3 py-2 font-medium">Source Type</th>
              <th className="px-3 py-2 font-medium">Category / Action</th>
              <th className="px-3 py-2 font-medium">Source</th>
              <th className="px-3 py-2 font-medium">Destination</th>
              <th className="px-3 py-2 font-medium">Host</th>
              <th className="px-3 py-2 font-medium">User</th>
              <th className="px-3 py-2 font-medium">HTTP</th>
            </tr>
          </thead>
          <tbody>
            {items.map((e) => {
              const path = detailSource === 'local'
                ? localEventPath(e.event_id) : eventPath(e.event_id);
              return (
                <tr
                  key={e.event_id}
                  onClick={() => path && navigate(path)}
                  className={`border-b border-white/5 transition hover:bg-white/[0.04] ${path ? 'cursor-pointer' : ''}`}
                >
                  <td className="px-3 py-3 align-top">
                    <div className="whitespace-nowrap text-xs text-slate-200">
                      <Timestamp value={e.timestamp} />
                    </div>
                    {/* The ID link keeps rows reachable by keyboard */}
                    {path ? (
                      <Link to={path} title={e.event_id} className="mt-1 block max-w-[13rem] truncate font-mono text-[10px] text-slate-500 hover:text-white">
                        {e.event_id}
                      </Link>
                    ) : (
                      <div className="mt-1 font-mono text-[10px] text-slate-500">Unknown</div>
                    )}
                  </td>
                  <td className="px-3 py-3 align-top text-xs text-slate-300">
                    {formatLabel(e.source_type) ?? <span className="italic text-slate-500">Unknown</span>}
                  </td>
                  <td className="px-3 py-3 align-top text-xs">
                    <div className="text-slate-300">{formatLabel(e.event_category) ?? '—'}</div>
                    <div className="text-slate-500">{formatLabel(e.event_action) ?? '—'}</div>
                  </td>
                  <td className="px-3 py-3 align-top">
                    <EntityLabel type="ip" value={e.src_ip} port={e.src_port} />
                  </td>
                  <td className="px-3 py-3 align-top">
                    <EntityLabel type="ip" value={e.dst_ip} port={e.dst_port} />
                  </td>
                  <td className="px-3 py-3 align-top">
                    <EntityLabel type="host" value={e.host} />
                  </td>
                  <td className="px-3 py-3 align-top">
                    <EntityLabel type="user" value={e.user} />
                  </td>
                  <td className="px-3 py-3 align-top">
                    <HttpCell http={e.http} />
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <div className="mt-3 px-3 text-xs text-slate-500">
        Showing {start}–{end} of {total}
      </div>
    </div>
  );
}
