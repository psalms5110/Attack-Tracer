import React from 'react';
import { getSeverityStyle } from '../utils/severity';
import { formatLabel } from '../utils/formatLabel';

export default function SeverityBadge({ level }) {
  return (
    <span className={`rounded-md border px-2 py-0.5 text-xs font-medium ${getSeverityStyle(level)}`}>
      {formatLabel(level) ?? 'Unknown'}
    </span>
  );
}