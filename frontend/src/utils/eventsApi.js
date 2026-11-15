// Read-only Events API adapter. Never forwards the raw Event/Evidence fields
// into the dashboard, even if an upstream response includes them unexpectedly.
const EVENT_FIELDS = [
  'schema_version', 'event_id', 'timestamp', 'source_type',
  'event_category', 'event_action', 'host', 'user', 'process',
  'src_ip', 'src_port', 'dst_ip', 'dst_port',
];
const SOURCE_TYPES = new Set(['nginx', 'suricata', 'auditd']);
const CATEGORIES = new Set(['web', 'network', 'host', 'authentication']);
const isObject = (value) => value !== null && typeof value === 'object' && !Array.isArray(value);
const isNonEmpty = (value) => typeof value === 'string' && value.trim().length > 0;
const isNullableString = (value) => value === null || isNonEmpty(value);
const isPort = (value) =>
  value === null || (Number.isInteger(value) && value >= 0 && value <= 65535);

function readEvent(value) {
  if (!isObject(value) || value.schema_version !== '0.1.0' ||
      !isNonEmpty(value.event_id) || !isNonEmpty(value.timestamp) ||
      !SOURCE_TYPES.has(value.source_type) ||
      !CATEGORIES.has(value.event_category) || !isNonEmpty(value.event_action)) {
    throw new Error('Invalid Event API response');
  }
  for (const field of ['host', 'user', 'process', 'src_ip', 'dst_ip']) {
    if (!isNullableString(value[field])) throw new Error('Invalid Event API response');
  }
  if (!isPort(value.src_port) || !isPort(value.dst_port)) {
    throw new Error('Invalid Event API response');
  }
  let http = null;
  if (value.http !== null) {
    if (!isObject(value.http) ||
        !isNullableString(value.http.method) || !isNullableString(value.http.url_path) ||
        !(value.http.status_code === null || (
          Number.isInteger(value.http.status_code) &&
          value.http.status_code >= 100 && value.http.status_code <= 599
        ))) {
      throw new Error('Invalid Event API response');
    }
    http = {
      method: value.http.method,
      url_path: value.http.url_path,
      status_code: value.http.status_code,
    };
  }
  return { ...Object.fromEntries(EVENT_FIELDS.map((field) => [field, value[field]])), http };
}

export function validateEventsPage(value) {
  if (!isObject(value) || !Array.isArray(value.items) ||
      !Number.isSafeInteger(value.total) || value.total < 0 ||
      !Number.isSafeInteger(value.limit) || value.limit < 1 || value.limit > 100 ||
      !Number.isSafeInteger(value.offset) || value.offset < 0 ||
      value.items.length > value.limit ||
      value.total < value.items.length) {
    throw new Error('Invalid Events API page');
  }
  return {
    items: value.items.map(readEvent),
    total: value.total, limit: value.limit, offset: value.offset,
  };
}

export async function fetchEventsPage({
  query = 'limit=20&offset=0',
  signal,
  fetchImpl = globalThis.fetch,
} = {}) {
  if (typeof fetchImpl !== 'function') throw new Error('API fetch unavailable');
  // Same-origin only. The Vite *development* proxy forwards /api to local
  // FastAPI. Production deployments must configure a same-origin reverse proxy.
  const response = await fetchImpl('/api/v1/events?' + query, {
    method: 'GET',
    headers: { Accept: 'application/json' },
    credentials: 'same-origin',
    signal,
  });
  if (!response.ok) throw new Error('Events API request failed');
  const contentType = response.headers?.get('content-type') ?? '';
  if (!/^application\/(?:[\w.+-]+\+)?json(?:\s*;|\s*$)/i.test(contentType)) {
    throw new Error('Unexpected Events API content type');
  }
  let data;
  try {
    data = await response.json();
  } catch {
    throw new Error('Invalid Events API JSON');
  }
  return validateEventsPage(data);
}
