import { useEffect, useState } from 'react';

// Runs one read-only Local API request.
// - `fetcher` must be a module-level function: fetcher({ ...args, signal }).
// - The result is tied to (args, attempt): a response for an older ID,
//   page or retry is never shown for the current one.
// - Errors never fall back to sample data, and error bodies are not exposed.
export function useLocalRequest(fetcher, args, enabled = true) {
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState({ key: null, status: 'idle', data: null });
  const argsKey = JSON.stringify(args ?? {});
  const key = JSON.stringify([argsKey, attempt]);

  useEffect(() => {
    if (!enabled) return undefined;
    const controller = new AbortController();
    fetcher({ ...JSON.parse(argsKey), signal: controller.signal }).then((data) => {
      if (!controller.signal.aborted) setState({ key, status: 'success', data });
    }).catch(() => {
      if (!controller.signal.aborted) setState({ key, status: 'error', data: null });
    });
    return () => controller.abort();
  }, [fetcher, argsKey, key, enabled]);

  const current = !enabled
    ? { status: 'idle', data: null }
    : state.key === key ? state : { status: 'loading', data: null };
  return { ...current, retry: () => setAttempt((value) => value + 1) };
}
