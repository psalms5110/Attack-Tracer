// Timeline display data (GET /incidents/{id}/timeline).
// The server's order and timestamp precision are kept as returned
// (요청서 2.3). Nothing is re-sorted, and order is not shown as causation.

const toMillis = (value) => {
  if (typeof value !== 'string' || value === '') return null;
  const t = Date.parse(value);
  return Number.isNaN(t) ? null : t;
};

export function buildTimelineView(timeline, incident) {
  if (!timeline || typeof timeline !== 'object' || Array.isArray(timeline)) {
    return { status: 'unavailable', items: [] };
  }
  if (incident && timeline.incident_id !== incident.incident_id) {
    return { status: 'mismatch', items: [] };
  }

  const raw = Array.isArray(timeline.items)
    ? timeline.items.filter(
        (item) => item && typeof item === 'object' && typeof item.event_id === 'string' && item.event_id !== '',
      )
    : [];
  const allowed = incident && Array.isArray(incident.event_ids) ? new Set(incident.event_ids) : null;

  let previous = null;
  const items = raw.map((item) => {
    const t = toMillis(item.observed_at);
    const sameTimeAsPrevious = t !== null && previous !== null && t === previous;
    previous = t;
    return {
      eventId: item.event_id,
      observedAt: typeof item.observed_at === 'string' ? item.observed_at : null,
      label: typeof item.label === 'string' && item.label !== '' ? item.label : null,
      category: typeof item.event_category === 'string' && item.event_category !== '' ? item.event_category : null,
      validTime: t !== null,
      sameTimeAsPrevious,
      outsideIncident: allowed ? !allowed.has(item.event_id) : false,
    };
  });

  return { status: items.length > 0 ? 'ok' : 'empty', items };
}
