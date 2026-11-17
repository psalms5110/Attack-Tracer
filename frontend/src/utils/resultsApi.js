// Opt-in, same-origin read-only adapter for Detection / Incident / Timeline.
// Project strictly to safe display fields; never forward reason/matched_fields,
// correlation descriptions, raw_ref or raw_event into the React UI.
const isObject = (value) => value !== null && typeof value === 'object' && !Array.isArray(value);
const nonEmpty = (value) => typeof value === 'string' && value.trim().length > 0;
const utc = (value) => typeof value === 'string'
  && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$/.test(value)
  && Number.isFinite(Date.parse(value));
const severities = new Set(['informational', 'low', 'medium', 'high', 'critical']);
const assessments = new Set(['suspicious_activity', 'attack_attempt', 'confirmed_activity']);
const statuses = new Set(['candidate', 'under_review', 'closed']);
const categories = new Set(['web', 'network', 'host', 'authentication']);

function ids(value, { empty = false } = {}) {
  return Array.isArray(value) && (empty || value.length > 0)
    && value.every(nonEmpty) && new Set(value).size === value.length;
}

function score(value) {
  return value === null || (
    typeof value === 'number' && Number.isFinite(value) && value >= 0 && value <= 1
  );
}

function readDetection(value) {
  if (!isObject(value) || value.schema_version !== '0.1.0'
    || !nonEmpty(value.detection_id) || !nonEmpty(value.rule_id)
    || !utc(value.detected_at) || !severities.has(value.severity)
    || !assessments.has(value.assessment) || !score(value.confidence)
    || !ids(value.event_ids)) {
    throw new Error('Invalid Detection API response');
  }
  return {
    detection_id: value.detection_id,
    rule_id: value.rule_id,
    detected_at: value.detected_at,
    severity: value.severity,
    assessment: value.assessment,
    confidence: value.confidence,
    event_ids: [...value.event_ids],
  };
}

function readIncident(value) {
  if (!isObject(value) || value.schema_version !== '0.1.0'
    || !nonEmpty(value.incident_id) || !statuses.has(value.status)
    || !utc(value.start_time) || !utc(value.end_time)
    || !(value.severity === null || severities.has(value.severity))
    || !score(value.confidence)
    || !ids(value.event_ids) || !ids(value.detection_ids, { empty: true })
    || !Array.isArray(value.correlation_reasons)) {
    throw new Error('Invalid Incident API response');
  }
  const eventSet = new Set(value.event_ids);
  const reasonIds = new Set();
  for (const reason of value.correlation_reasons) {
    if (!isObject(reason) || !nonEmpty(reason.reason_id)
      || !ids(reason.event_ids)
      || !reason.event_ids.every((id) => eventSet.has(id))
      || reasonIds.has(reason.reason_id)) {
      throw new Error('Invalid Incident reason reference');
    }
    reasonIds.add(reason.reason_id);
  }
  return {
    incident_id: value.incident_id,
    status: value.status,
    start_time: value.start_time,
    end_time: value.end_time,
    severity: value.severity,
    confidence: value.confidence,
    event_ids: [...value.event_ids],
    detection_ids: [...value.detection_ids],
    reason_count: reasonIds.size,
  };
}

function readPage(value, projection) {
  if (!isObject(value) || !Array.isArray(value.items)
    || !Number.isSafeInteger(value.total) || value.total < 0
    || !Number.isSafeInteger(value.limit) || value.limit !== 20
    || value.offset !== 0 || value.items.length > value.limit
    || value.total < value.items.length) {
    throw new Error('Invalid Results API page');
  }
  return { total: value.total, items: value.items.map(projection) };
}

async function fetchJson(path, { signal, fetchImpl }) {
  if (typeof fetchImpl !== 'function') throw new Error('Local API unavailable');
  const response = await fetchImpl(path, {
    method: 'GET',
    headers: { Accept: 'application/json' },
    credentials: 'same-origin',
    cache: 'no-store',
    signal,
  });
  if (!response.ok) throw new Error('Local Results API request failed');
  const type = response.headers?.get('content-type') ?? '';
  if (!/^application\/(?:[\w.+-]+\+)?json(?:\s*;|\s*$)/i.test(type)) {
    throw new Error('Invalid Results API content type');
  }
  try {
    return await response.json();
  } catch {
    throw new Error('Invalid Results API JSON');
  }
}

export async function fetchResultsOverview({
  signal, fetchImpl = globalThis.fetch,
} = {}) {
  const options = { signal, fetchImpl };
  const [detections, incidents] = await Promise.all([
    fetchJson('/api/v1/detections?limit=20&offset=0', options),
    fetchJson('/api/v1/incidents?limit=20&offset=0', options),
  ]);
  return {
    detections: readPage(detections, readDetection),
    incidents: readPage(incidents, readIncident),
  };
}

export async function fetchIncidentTimeline({
  incident, signal, fetchImpl = globalThis.fetch,
} = {}) {
  if (!incident || !nonEmpty(incident.incident_id) || !ids(incident.event_ids)) {
    throw new Error('Invalid selected Incident');
  }
  const path = '/api/v1/incidents/' + encodeURIComponent(incident.incident_id) + '/timeline';
  const response = await fetchJson(path, { signal, fetchImpl });
  if (!isObject(response) || response.incident_id !== incident.incident_id
    || !Array.isArray(response.items)) {
    throw new Error('Invalid Timeline API response');
  }
  const allowed = new Set(incident.event_ids);
  const seen = new Set();
  const items = response.items.map((item) => {
    if (!isObject(item) || !nonEmpty(item.event_id) || !utc(item.observed_at)
      || !categories.has(item.event_category) || !allowed.has(item.event_id)
      || seen.has(item.event_id)) {
      throw new Error('Invalid Timeline Event reference');
    }
    seen.add(item.event_id);
    // API item.label can include untrusted event_action; do not forward it.
    return { event_id: item.event_id, observed_at: item.observed_at, event_category: item.event_category };
  });
  if (seen.size !== allowed.size) throw new Error('Incomplete Incident timeline');
  return { incident_id: incident.incident_id, items };
}
