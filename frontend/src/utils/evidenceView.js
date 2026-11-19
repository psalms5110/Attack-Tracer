import { maskSensitive } from './maskSensitive.js';

// Evidence display data is masked once, at the boundary, before any field is
// rendered. Components read only from the returned view, so a newly added
// field cannot skip masking by accident.
// Presentation-only defense in depth: the Backend must still sanitize evidence.

const isPlainObject = (value) =>
  value !== null && typeof value === 'object' && !Array.isArray(value);

// Masked value -> display string. Returns null for missing values so the
// caller can show the agreed "Unknown" state instead of an empty string.
export const toDisplayText = (value) => {
  if (value === null || value === undefined || value === '') return null;
  return typeof value === 'object' ? JSON.stringify(value) : String(value);
};

export function buildEvidenceView(event, detection) {
  if (!isPlainObject(event)) return null;

  const safeEvent = maskSensitive(event);
  const safeDetection = isPlainObject(detection) ? maskSensitive(detection) : null;
  const rawEvent = safeEvent.raw_event;

  return {
    event: safeEvent,
    http: isPlainObject(safeEvent.http) ? safeEvent.http : null,
    rawRef: isPlainObject(safeEvent.raw_ref) ? safeEvent.raw_ref : null,
    sourceFields: isPlainObject(safeEvent.source_fields)
      ? Object.entries(safeEvent.source_fields)
      : [],
    detection: safeDetection,
    matchedFields:
      safeDetection && isPlainObject(safeDetection.matched_fields)
        ? Object.entries(safeDetection.matched_fields)
        : [],
    rawText:
      rawEvent === null || rawEvent === undefined
        ? null
        : typeof rawEvent === 'string'
          ? rawEvent
          : JSON.stringify(rawEvent, null, 2),
    rawEntries: rawEvent && typeof rawEvent === 'object' ? Object.entries(rawEvent) : null,
  };
}