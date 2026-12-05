// One data mode for the whole UI, carried in the URL (?source=local) so that
// refresh and back/forward keep it. Sample is the default; Local is an
// explicit opt-in and never falls back to sample data.

export const SAMPLE = 'sample';
export const LOCAL = 'local';

export const modeFromSearch = (search) =>
  new URLSearchParams(search ?? '').get('source') === LOCAL ? LOCAL : SAMPLE;

// Add or remove ?source=local on a path, keeping other query params.
// `params` sets (or with null/undefined removes) extra query keys.
export function withMode(path, mode, params = {}) {
  if (typeof path !== 'string' || path === '') return null;
  const [base, query = ''] = path.split('?');
  const search = new URLSearchParams(query);
  for (const [key, value] of Object.entries(params)) {
    if (value === null || value === undefined || value === '') search.delete(key);
    else search.set(key, String(value));
  }
  if (mode === LOCAL) search.set('source', LOCAL);
  else search.delete('source');
  const text = search.toString();
  return text ? `${base}?${text}` : base;
}

// Where the mode switch should go: detail pages fall back to their list,
// because sample and local records do not share IDs.
export function modeSwitchTarget(pathname, mode) {
  const top = `/${(pathname ?? '/').split('/').filter(Boolean)[0] ?? ''}`;
  const known = ['/', '/events', '/detections', '/incidents'];
  return withMode(known.includes(top) ? top : '/', mode);
}
