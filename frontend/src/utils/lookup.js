// Reference lookups by ID. Missing or malformed input returns null / [] so the
// page can show its not-found or empty state instead of guessing.

export const findById = (items, key, id) => {
  if (!Array.isArray(items) || typeof id !== 'string' || id === '') return null;
  return items.find((item) => item && item[key] === id) ?? null;
};

export const detectionsForEvent = (detections, eventId) => {
  if (!Array.isArray(detections) || typeof eventId !== 'string' || eventId === '') return [];
  return detections.filter(
    (d) => d && Array.isArray(d.event_ids) && d.event_ids.includes(eventId),
  );
};
