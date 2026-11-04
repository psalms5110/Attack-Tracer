import React from 'react';

export default function Confidence({ value }) {
  if (value === null || value === undefined) {
    return <span className="text-xs italic text-slate-500">Not scored</span>;
  }
  return <span className="text-xs tabular-nums text-slate-300">{value}</span>;
}