// Detail paths are built from opaque IDs. IDs are URL-encoded and never parsed
// for meaning (api-contract.md 1장).

const encodeId = (id) =>
  typeof id === 'string' && id.trim() !== '' ? encodeURIComponent(id) : null;

export const eventPath = (eventId) => {
  const id = encodeId(eventId);
  return id ? `/events/${id}` : null;
};

export const detectionPath = (detectionId) => {
  const id = encodeId(detectionId);
  return id ? `/detections/${id}` : null;
};
