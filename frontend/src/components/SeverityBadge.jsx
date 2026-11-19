import React from 'react';
import { getSeverityLabel, getSeverityStyle } from '../utils/severity';

export default function SeverityBadge({ level }) {
  const label = getSeverityLabel(level);
  return (
    <span
      className={`rounded-md border px-2 py-0.5 text-xs font-medium ${getSeverityStyle(level)}`}
      title={`Severity: ${label}`}
      aria-label={`Severity: ${label}`}
    >
      {label}
    </span>
  );
}