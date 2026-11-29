// Only fixed codes have display text. No arbitrary server prose is rendered.
const own = (table, key) => typeof key === 'string' && Object.hasOwn(table, key);
export const basisLabels = Object.freeze({
  recon: 'Stored rule result: distinct TCP destination ports observed within a reviewed time window. Reconnaissance is a possibility, not a confirmed attack.',
  web: 'Stored rule result: suspicious input indicator in the reviewed web request. Exploitation success is not established.',
  host: 'Stored rule result: successful shell execution recorded for a reviewed service identity. Request causation and compromise are not established.',
  outbound: 'Stored rule result: flow matching a reviewed outbound endpoint. Connection success and data exfiltration are not established.',
});
export const titleLabels = Object.freeze({
  http_pair: 'Review candidate: cross-source HTTP observations',
  recon_web: 'Review candidate: Recon and Web observations',
  full_scenario: 'Review candidate: Recon, Web, Host and Outbound observations',
});
export const reasonLabels = Object.freeze({
  http_pair: 'Stored rationale: HTTP observations from two sensors match on reviewed request attributes. Same request is inferred.',
  recon_web: 'Stored rationale: reviewed network endpoints and ordering associate reconnaissance and web observations. Causation is inferred.',
  web_host: 'Stored rationale: reviewed request-to-process evidence associates web and host observations. Compromise is not established.',
  host_outbound: 'Stored rationale: reviewed process-to-socket-to-flow evidence associates host and outbound observations. Exfiltration is not established.',
  host_outbound_flow_start: 'Stored rationale: reviewed process-to-socket-to-flow evidence associates host and outbound observations using flow start time. Exfiltration is not established.',
});
const exact = (v, keys) => v !== null && typeof v === 'object' && !Array.isArray(v)
  && Object.keys(v).length === keys.length && keys.every(k => Object.hasOwn(v, k));
const code = (table, value) => value === null || own(table, value);
export function readDetectionDisplay(value, detectionId) {
  const keys = ['detection_id', 'basis_code', 'unique_dst_port_count', 'observed_span_seconds', 'time_window_seconds'];
  if (!exact(value, keys) || value.detection_id !== detectionId || !code(basisLabels, value.basis_code)) throw new Error('Invalid detection display');
  const n = value.unique_dst_port_count;
  const t = value.observed_span_seconds;
  const w = value.time_window_seconds;
  if (value.basis_code === 'recon'
    ? !(Number.isSafeInteger(n) && n >= 2 && n <= 65536 && Number.isFinite(t) && t >= 0
      && Number.isFinite(w) && w > 0 && w <= 600 && t <= w)
    : [n, t, w].some(x => x !== null)) throw new Error('Invalid display metrics');
  return { ...value };
}
export function readIncidentDisplay(value, incidentId, reasonIds) {
  if (!exact(value, ['incident_id', 'title_code', 'reasons']) || value.incident_id !== incidentId
    || !code(titleLabels, value.title_code) || !Array.isArray(value.reasons)
    || value.reasons.length !== reasonIds.length) throw new Error('Invalid incident display');
  const remaining = new Set(reasonIds);
  const reasons = value.reasons.map(r => {
    if (!exact(r, ['reason_id', 'reason_code']) || !remaining.delete(r.reason_id)
      || !code(reasonLabels, r.reason_code)) throw new Error('Invalid reason display');
    return { ...r };
  });
  if (remaining.size) throw new Error('Missing reason display');
  return { incident_id: incidentId, title_code: value.title_code, reasons };
}
