// Log Source distribution (요청서 1.2). Counts come from the Events list API
// `total` per source_type. Ratios use the same query scope's total; they are
// omitted when the total is 0 or the parts no longer add up (data changed
// between requests). A zero count is not read as a sensor failure.

export const LOG_SOURCES = [
  { type: 'suricata', label: 'Suricata', category: 'Network' },
  { type: 'nginx', label: 'Nginx', category: 'Web' },
  { type: 'auditd', label: 'auditd', category: 'Host' },
];

const isCount = (value) => Number.isSafeInteger(value) && value >= 0;

export function buildSourceDistribution(total, counts) {
  if (!isCount(total) || !counts || typeof counts !== 'object') {
    return { status: 'invalid', rows: [], total: null, ratios: false };
  }
  const rows = LOG_SOURCES.map((s) => ({
    ...s,
    count: isCount(counts[s.type]) ? counts[s.type] : null,
  }));
  if (rows.some((r) => r.count === null)) {
    return { status: 'invalid', rows: [], total: null, ratios: false };
  }
  const sum = rows.reduce((acc, r) => acc + r.count, 0);
  const ratios = total > 0 && sum === total;
  const max = Math.max(0, ...rows.map((r) => r.count));
  return {
    status: total === 0 ? 'empty' : 'ok',
    total,
    ratios,
    mismatch: total > 0 && sum !== total,
    rows: rows.map((r) => ({
      ...r,
      ratio: ratios ? r.count / total : null,
      width: max > 0 ? r.count / max : 0,
    })),
  };
}

// Sample mode: count the sample items themselves (no API).
export function sampleSourceCounts(items) {
  const counts = Object.fromEntries(LOG_SOURCES.map((s) => [s.type, 0]));
  for (const item of Array.isArray(items) ? items : []) {
    if (item && Object.hasOwn(counts, item.source_type)) counts[item.source_type] += 1;
  }
  return counts;
}

export const isLogSourceType = (value) => LOG_SOURCES.some((s) => s.type === value);
