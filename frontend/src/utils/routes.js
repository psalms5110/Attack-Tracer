// Detail paths are built from opaque IDs. IDs are URL-encoded and never parsed
// for meaning (api-contract.md 1장).

const encodeId = (id) =>
  typeof id === 'string' && id.trim() !== '' ? encodeURIComponent(id) : null;

const pathFor = (base) => (rawId) => {
  const id = encodeId(rawId);
  return id ? `${base}/${id}` : null;
};

export const eventPath = pathFor('/events');
export const detectionPath = pathFor('/detections');
export const incidentPath = pathFor('/incidents');

// Explicit opt-in: regular /incidents/:id routes remain sample-only.
export const localIncidentPath = (id) => {
  const path = incidentPath(id);
  return path ? `${path}?source=local` : null;
};

// Local API is never the default: it requires an explicit opt-in query.
export const localEventPath = (rawId) => {
  const path = eventPath(rawId);
  return path ? `${path}?source=local` : null;
};
