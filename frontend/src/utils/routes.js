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
