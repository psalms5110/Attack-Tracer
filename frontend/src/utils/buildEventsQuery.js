
const FILTER_KEYS = ['source_type', 'from', 'to', 'src_ip'];

export function buildEventsQuery(filters = {}, { limit = 20, offset = 0 } = {}) {
  const params = new URLSearchParams();
  FILTER_KEYS.forEach((key) => {
    const raw = filters[key];
    const value = typeof raw === 'string' ? raw.trim() : raw;
    if (value !== undefined && value !== null && value !== '') params.set(key, value);
  });
  params.set('limit', String(limit));
  params.set('offset', String(offset));
  return params.toString();
}