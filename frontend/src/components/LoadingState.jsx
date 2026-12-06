import React from 'react';

export default function LoadingState({ message = 'Loading...' }) {
  return (
    <div role="status" className="flex flex-col items-center justify-center gap-3 py-10 text-slate-400">
      <div aria-hidden="true" className="h-6 w-6 animate-spin rounded-full border-2 border-white/15 border-t-blue-400" />
      <p className="text-sm">{message}</p>
    </div>
  );
}