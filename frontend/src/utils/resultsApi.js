import { eventActionLabel, relationLabel } from './observationDisplay.js';
import { readDetectionDisplay, readIncidentDisplay } from './resultDisplay.js';
import { resultQuery, matchesResultFilters } from './resultFilters.js';
import { readDetectionStatistics } from './detectionStatistics.js';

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

async function fetchJson(path, { signal, fetchImpl, notFoundAsNull = false }) {
  if (typeof fetchImpl !== 'function') throw new Error('Local API unavailable');
  const response = await fetchImpl(path, {
    method: 'GET',
    headers: { Accept: 'application/json' },
    credentials: 'same-origin',
    cache: 'no-store',
    signal,
  });
  if (notFoundAsNull && response.status === 404) return null;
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
    // Only known category/action combinations produce a fixed label.
    const label = eventActionLabel(item.event_category, item.label);
    return { event_id: item.event_id, observed_at: item.observed_at, event_category: item.event_category,
      ...(label === null ? {} : { label }) };
  });
  if (seen.size !== allowed.size) throw new Error('Incomplete Incident timeline');
  return { incident_id: incident.incident_id, items };
}

/**
 * Read one explicitly selected local Incident, not a sample fallback.
 * Project to reference IDs and contract-approved summary fields only:
 * never forward title, reason descriptions, raw evidence, or arbitrary JSON.
 */
export async function fetchLocalIncidentDetail({
  incidentId, signal, fetchImpl = globalThis.fetch,
} = {}) {
  if (!nonEmpty(incidentId)) throw new Error('Invalid Incident ID');
  const path = '/api/v1/incidents/' + encodeURIComponent(incidentId);
  const response = await fetchJson(path, { signal, fetchImpl });
  if (!isObject(response) || response.incident_id !== incidentId) {
    throw new Error('Incident ID does not match request');
  }
  const projected = readIncident(response);
  if (Date.parse(projected.start_time) > Date.parse(projected.end_time)
    || response.correlation_reasons.some((reason) => !nonEmpty(reason.description))) {
    throw new Error('Invalid Incident detail contract');
  }
  return {
    ...projected,
    reasons: response.correlation_reasons.map((reason) => ({
      reason_id: reason.reason_id,
      event_ids: [...reason.event_ids],
    })),
  };
}

/**
 * Read a previously stored graph only for an explicitly selected Incident.
 * 404 means there is no stored path; other HTTP/contract errors fail closed.
 * No backend-provided labels or free-text relation strings are forwarded.
 */
export async function fetchLocalAttackPath({
  incident, signal, fetchImpl = globalThis.fetch,
} = {}) {
  if (!incident || !nonEmpty(incident.incident_id) || !ids(incident.event_ids)
    || !Array.isArray(incident.reasons)) {
    throw new Error('Invalid selected Incident for Attack Path');
  }
  const path = '/api/v1/incidents/' + encodeURIComponent(incident.incident_id) + '/attack-path';
  const response = await fetchJson(path, {
    signal, fetchImpl, notFoundAsNull: true,
  });
  if (response === null) return { status: 'missing', nodes: [], edges: [] };
  if (!isObject(response) || response.incident_id !== incident.incident_id
    || !Array.isArray(response.nodes) || !Array.isArray(response.edges)) {
    throw new Error('Invalid Attack Path contract');
  }

  const incidentEvents = new Set(incident.event_ids);
  const reasons = new Map();
  for (const reason of incident.reasons) {
    if (!isObject(reason) || !nonEmpty(reason.reason_id)
      || reasons.has(reason.reason_id) || !ids(reason.event_ids)
      || !reason.event_ids.every((eventId) => incidentEvents.has(eventId))) {
      throw new Error('Invalid Incident reasons for Attack Path');
    }
    reasons.set(reason.reason_id, new Set(reason.event_ids));
  }

  const allowedTypes = new Set([
    'ip', 'host', 'service', 'process', 'user', 'file', 'domain', 'network', 'activity',
  ]);
  const nodeMap = new Map();
  const nodes = response.nodes.map((node) => {
    if (!isObject(node) || !nonEmpty(node.node_id)
      || !nonEmpty(node.entity_type) || !nonEmpty(node.label)
      || nodeMap.has(node.node_id)) {
      throw new Error('Invalid Attack Path node');
    }
    const projected = {
      node_id: node.node_id,
      entity_type: allowedTypes.has(node.entity_type) ? node.entity_type : 'entity',
    };
    nodeMap.set(node.node_id, projected);
    return projected;
  });

  const edgeIds = new Set();
  const edges = response.edges.map((edge) => {
    if (!isObject(edge) || !nonEmpty(edge.edge_id)
      || edgeIds.has(edge.edge_id) || !nonEmpty(edge.from_node)
      || !nonEmpty(edge.to_node) || !nodeMap.has(edge.from_node)
      || !nodeMap.has(edge.to_node) || !nonEmpty(edge.relation)
      || !['observed', 'inferred'].includes(edge.evidence_kind)
      || !ids(edge.event_ids)
      || !edge.event_ids.every((eventId) => incidentEvents.has(eventId))
      || !(edge.reason_id === null || nonEmpty(edge.reason_id))) {
      throw new Error('Invalid Attack Path edge');
    }
    if (edge.evidence_kind === 'inferred' && !nonEmpty(edge.reason_id)) {
      throw new Error('Inferred Attack Path edge has no Reason');
    }
    if (edge.reason_id !== null) {
      const reasonEvents = reasons.get(edge.reason_id);
      if (!reasonEvents || !edge.event_ids.every((id) => reasonEvents.has(id))) {
        throw new Error('Invalid Attack Path reason reference');
      }
    }
    edgeIds.add(edge.edge_id);
    const label = relationLabel(edge.evidence_kind, edge.relation);
    return {
      edge_id: edge.edge_id,
      from_node: edge.from_node,
      to_node: edge.to_node,
      evidence_kind: edge.evidence_kind,
      event_ids: [...edge.event_ids],
      reason_id: edge.reason_id,
      ...(label === null ? {} : { relation_label: label }),
    };
  });
  return { status: 'available', nodes, edges };
}

/* ------------------------------------------------------------------
 * Page-level reads for the Dashboard and list/detail pages (요청서 1, 2, 3).
 * Same projections as above plus two code-like fields (detection_type,
 * rule_version) validated as plain identifiers. No free text is forwarded.
 * ------------------------------------------------------------------ */

const codeLike = (value) => typeof value === 'string' && /^[a-z0-9_]{1,64}$/.test(value);
const versionLike = (value) => typeof value === 'string' && /^\d{1,4}\.\d{1,4}\.\d{1,4}$/.test(value);

function readDetectionSummary(value) {
  const base = readDetection(value);
  if (!codeLike(value.detection_type)
    || !(value.rule_version === null || value.rule_version === undefined || versionLike(value.rule_version))) {
    throw new Error('Invalid Detection API response');
  }
  return {
    ...base,
    detection_type: value.detection_type,
    rule_version: value.rule_version ?? null,
  };
}

function checkPaging(limit, offset) {
  if (!Number.isSafeInteger(limit) || limit < 1 || limit > 100
    || !Number.isSafeInteger(offset) || offset < 0) {
    throw new Error('Invalid page request');
  }
}

function readRequestedPage(value, projection, limit, offset) {
  if (!isObject(value) || !Array.isArray(value.items)
    || !Number.isSafeInteger(value.total) || value.total < 0
    || value.limit !== limit || value.offset !== offset
    || value.items.length > limit
    || (offset >= value.total && value.items.length !== 0)
    || (value.items.length > 0 && value.total < offset + value.items.length)) {
    throw new Error('Invalid Results API page');
  }
  return { total: value.total, limit, offset, items: value.items.map(projection) };
}

export async function fetchDetectionsPage({
  limit = 20, offset = 0, filters = {}, signal, fetchImpl = globalThis.fetch,
} = {}) {
  checkPaging(limit, offset);
  const query = resultQuery('detections', limit, offset, filters);
  const body = await fetchJson('/api/v1/detections?' + query, { signal, fetchImpl });
  const page = readRequestedPage(body, readDetectionSummary, limit, offset);
  if (!page.items.every(item => matchesResultFilters('detections', item, filters))) {
    throw new Error('Results API page does not match filters');
  }
  return page;
}

export async function fetchIncidentsPage({
  limit = 20, offset = 0, filters = {}, signal, fetchImpl = globalThis.fetch,
} = {}) {
  checkPaging(limit, offset);
  const query = resultQuery('incidents', limit, offset, filters);
  const body = await fetchJson('/api/v1/incidents?' + query, { signal, fetchImpl });
  const page = readRequestedPage(body, readIncident, limit, offset);
  if (!page.items.every(item => matchesResultFilters('incidents', item, filters))) {
    throw new Error('Results API page does not match filters');
  }
  return page;
}

/** Read one Detection. reason / matched_fields are not forwarded (display contract pending). */
export async function fetchLocalDetectionDetail({
  detectionId, signal, fetchImpl = globalThis.fetch,
} = {}) {
  if (!nonEmpty(detectionId)) throw new Error('Invalid Detection ID');
  const body = await fetchJson('/api/v1/detections/' + encodeURIComponent(detectionId), { signal, fetchImpl });
  if (!isObject(body) || body.detection_id !== detectionId) {
    throw new Error('Detection ID does not match request');
  }
  return readDetectionSummary(body);
}

/** Collection size from the list endpoint's `total` (limit=1). Items are not read. */
const COLLECTIONS = new Set(['events', 'detections', 'incidents']);
export async function fetchCollectionTotal({
  collection, sourceType = null, signal, fetchImpl = globalThis.fetch,
} = {}) {
  if (!COLLECTIONS.has(collection)) throw new Error('Unknown collection');
  if (sourceType !== null && !(collection === 'events' && ['nginx', 'suricata', 'auditd'].includes(sourceType))) {
    throw new Error('Invalid source type filter');
  }
  const filter = sourceType ? `&source_type=${sourceType}` : '';
  const body = await fetchJson(`/api/v1/${collection}?limit=1&offset=0${filter}`, { signal, fetchImpl });
  if (!isObject(body) || !Array.isArray(body.items)
    || !Number.isSafeInteger(body.total) || body.total < 0
    || body.limit !== 1 || body.offset !== 0
    || body.items.length > 1 || body.total < body.items.length) {
    throw new Error('Invalid Results API page');
  }
  return body.total;
}

/** Event counts per Log Source plus the overall total, read in one step (요청서 1.2). */
export async function fetchSourceDistribution({ signal, fetchImpl = globalThis.fetch } = {}) {
  const sources = ['suricata', 'nginx', 'auditd'];
  const [total, ...parts] = await Promise.all([
    fetchCollectionTotal({ collection: 'events', signal, fetchImpl }),
    ...sources.map((sourceType) => fetchCollectionTotal({ collection: 'events', sourceType, signal, fetchImpl })),
  ]);
  return { total, counts: Object.fromEntries(sources.map((s, i) => [s, parts[i]])) };
}

/** Incident detail + its stored Attack Path, for the Dashboard preview (요청서 1.6). */
export async function fetchIncidentPathPreview({ incidentId, signal, fetchImpl = globalThis.fetch } = {}) {
  const incident = await fetchLocalIncidentDetail({ incidentId, signal, fetchImpl });
  const graph = await fetchLocalAttackPath({ incident, signal, fetchImpl });
  return { incident, graph };
}


/** One validated full-collection count snapshot; never aggregate the current page. */
export async function fetchDetectionStatistics({
  signal, fetchImpl = globalThis.fetch,
} = {}) {
  const body = await fetchJson('/api/v1/statistics/detections', { signal, fetchImpl });
  return readDetectionStatistics(body);
}


export async function fetchDetectionDisplay({ detectionId, signal, fetchImpl = globalThis.fetch } = {}) {
  if (!nonEmpty(detectionId)) throw new Error('Invalid Detection ID');
  return readDetectionDisplay(await fetchJson('/api/v1/detections/' + encodeURIComponent(detectionId) + '/display', { signal, fetchImpl }), detectionId);
}
export async function fetchIncidentDisplay({ incidentId, reasonIds, signal, fetchImpl = globalThis.fetch } = {}) {
  if (!nonEmpty(incidentId) || !ids(reasonIds, { empty: true })) throw new Error('Invalid Incident display request');
  return readIncidentDisplay(await fetchJson('/api/v1/incidents/' + encodeURIComponent(incidentId) + '/display', { signal, fetchImpl }), incidentId, reasonIds);
}
