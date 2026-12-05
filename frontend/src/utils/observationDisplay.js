// Fixed vocabulary. No untrusted action or relation string enters a label.
const ACTIONS = Object.freeze({
  http_request: 'HTTP request observed', access_log: 'Web access record',
  flow: 'Network flow observed', dns: 'DNS observation',
  suricata_alert: 'IDS alert observed', process_exec: 'Process execution observed',
  process_execution: 'Process execution observed',
});
const CATEGORY_ACTIONS = {
  web: ['http_request', 'access_log'],
  network: ['flow', 'dns', 'suricata_alert'],
  host: ['process_exec', 'process_execution'],
};
export function eventActionLabel(category, action) {
  return Object.hasOwn(CATEGORY_ACTIONS, category) && CATEGORY_ACTIONS[category].includes(action)
    ? ACTIONS[action] : null;
}
const OBSERVED = Object.freeze({
  recorded_source: 'Recorded source endpoint',
  recorded_destination: 'Recorded destination endpoint',
  recorded_host_execution: 'Recorded host execution',
});
const INFERRED = Object.freeze({
  candidate_recon_precedes_web: 'Recon / Web association (inferred)',
  candidate_web_precedes_host: 'Web / Host association (inferred)',
  candidate_host_precedes_outbound: 'Host / Outbound association (inferred)',
});
export function relationLabel(kind, relation) {
  const table = kind === 'observed' ? OBSERVED : kind === 'inferred' ? INFERRED : null;
  return table && typeof relation === 'string' && Object.hasOwn(table, relation) ? table[relation] : null;
}
const sourceActions = {
  nginx: ['http_request', 'access_log'],
  suricata: ['http_request', 'flow', 'dns', 'suricata_alert'],
  auditd: ['process_exec'],
};
const methods = ['GET', 'HEAD', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS', 'CONNECT', 'TRACE'];
export function readEventDisplay(body, eventId) {
  const keys = ['event_id', 'timestamp', 'source_type', 'event_category', 'action_code', 'http_method', 'http_status'];
  if (!body || typeof body !== 'object' || Array.isArray(body)
    || Object.keys(body).length !== keys.length || !keys.every(k => Object.hasOwn(body, k))
    || body.event_id !== eventId || typeof body.timestamp !== 'string'
    || !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$/.test(body.timestamp)
    || !Number.isFinite(Date.parse(body.timestamp))
    || !Object.hasOwn(sourceActions, body.source_type)
    || !['web', 'network', 'host', 'authentication'].includes(body.event_category)
    || (body.action_code !== null && (!sourceActions[body.source_type].includes(body.action_code)
      || !eventActionLabel(body.event_category, body.action_code)))
    || (body.http_method !== null && !methods.includes(body.http_method))
    || (body.http_status !== null && !(Number.isInteger(body.http_status) && body.http_status >= 100 && body.http_status <= 599))
    || (body.action_code !== 'http_request' && (body.http_method !== null || body.http_status !== null))) {
    throw new Error('Invalid controlled Event display');
  }
  return { ...body };
}
