// Query pagination helpers for the opt-in Events API preview.
// Keep all existing EventFilter values intact when changing pages.
export function withEventsOffset(query, offset) {
  if (typeof query !== 'string' || !Number.isSafeInteger(offset) || offset < 0) {
    throw new Error('Invalid Events page offset');
  }
  const params = new URLSearchParams(query);
  params.set('offset', String(offset));
  return params.toString();
}

export function eventsPageNavigation({ total, limit, offset }) {
  if (![total, limit, offset].every(Number.isSafeInteger) ||
      total < 0 || limit < 1 || offset < 0) {
    throw new Error('Invalid Events pagination');
  }
  return {
    page: Math.floor(offset / limit) + 1,
    hasPrevious: offset > 0,
    hasNext: offset + limit < total,
    previousOffset: Math.max(0, offset - limit),
    nextOffset: offset + limit,
  };
}
