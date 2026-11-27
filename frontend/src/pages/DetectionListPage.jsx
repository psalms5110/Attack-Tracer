import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import PageHeader from '../components/PageHeader';
import EmptyState from '../components/EmptyState';
import SeverityBadge from '../components/SeverityBadge';
import Confidence from '../components/Confidence';
import Timestamp from '../components/Timestamp';
import { formatLabel } from '../utils/formatLabel';
import { detectionPath } from '../utils/routes';
import { sampleDetections } from '../mocks/sampleData';
import LocalDetectionList from '../components/LocalDetectionList';
import { useDataMode } from '../hooks/useDataMode';
import { LOCAL } from '../utils/dataMode';

function SampleDetectionList() {
  const navigate = useNavigate();

  return (
    <div className="space-y-6 p-2 text-left text-slate-100">
      <PageHeader
        title="Detections"
        description="Rule-based findings. Each detection shows the rule that produced it."
      />

      <div className="glass-card p-6">
        {sampleDetections.length === 0 ? (
          <EmptyState message="No detections found." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[800px] text-left text-sm">
              <thead>
                <tr className="border-b border-white/10 text-[11px] uppercase tracking-wider text-slate-500">
                  <th className="px-3 py-2 font-medium">Detected</th>
                  <th className="px-3 py-2 font-medium">Type</th>
                  <th className="px-3 py-2 font-medium">Severity</th>
                  <th className="px-3 py-2 font-medium">Rule</th>
                  <th className="px-3 py-2 font-medium">Assessment</th>
                  <th className="px-3 py-2 font-medium">Confidence</th>
                  <th className="px-3 py-2 font-medium">Events</th>
                </tr>
              </thead>
              <tbody>
                {sampleDetections.map((d) => {
                  const path = detectionPath(d.detection_id);
                  return (
                    <tr
                      key={d.detection_id}
                      onClick={() => path && navigate(path)}
                      className="cursor-pointer border-b border-white/5 transition hover:bg-white/[0.04]"
                    >
                      <td className="px-3 py-3 align-top">
                        <div className="whitespace-nowrap text-xs text-slate-200">
                          <Timestamp value={d.detected_at} />
                        </div>
                        {path ? (
                          <Link to={path} className="mt-1 block font-mono text-[10px] text-slate-500 hover:text-white">
                            {d.detection_id}
                          </Link>
                        ) : (
                          <div className="mt-1 font-mono text-[10px] text-slate-500">Unknown</div>
                        )}
                      </td>
                      <td className="px-3 py-3 align-top text-xs text-slate-300">
                        {formatLabel(d.detection_type) ?? 'Unknown'}
                      </td>
                      <td className="px-3 py-3 align-top">
                        <SeverityBadge level={d.severity} />
                      </td>
                      <td className="px-3 py-3 align-top font-mono text-xs text-slate-300">
                        {d.rule_id ?? 'Unknown'}
                      </td>
                      <td className="px-3 py-3 align-top text-xs text-slate-400">
                        {formatLabel(d.assessment) ?? 'Unknown'}
                      </td>
                      <td className="px-3 py-3 align-top text-xs">
                        <Confidence value={d.confidence} />
                      </td>
                      <td className="px-3 py-3 align-top text-xs tabular-nums text-slate-400">
                        {Array.isArray(d.event_ids) ? d.event_ids.length : 0}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

export default function DetectionListPage() {
  const local = useDataMode() === LOCAL;
  return local ? (
    <div className="space-y-6 p-2 text-left text-slate-100">
      <PageHeader
        title="Detections"
        mode={LOCAL}
        description="Rule-based findings from the local API. Each detection shows the rule that produced it."
      />
      <div className="glass-card p-6">
        <LocalDetectionList />
      </div>
    </div>
  ) : (
    <SampleDetectionList />
  );
}
