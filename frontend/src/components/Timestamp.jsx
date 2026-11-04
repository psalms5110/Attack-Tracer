import React from 'react';
import { formatUtc } from '../utils/formatTime';

export default function Timestamp({ value }) {
  const text = formatUtc(value);
  if (!text) {
    return <span className="text-xs italic text-slate-500">Unknown time</span>;
  }
  return (
    <time dateTime={value} className="tabular-nums">
      {text}
    </time>
  );
}