import { SEVERITY_LEVELS } from './severity.js';

// Fixed API buckets, matching DetectionStatistics in backend/app/api/schemas.py.
export const RULE_BUCKETS = Object.freeze(['DET-001', 'DET-002', 'DET-003', 'DET-004', 'other']);
export const SEVERITY_BUCKETS = Object.freeze([...SEVERITY_LEVELS].reverse().concat('unknown'));

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const count = (v) => Number.isSafeInteger(v) && v >= 0;
const exactKeys = (v, keys) => isObject(v) && Object.keys(v).length === keys.length
  && keys.every((key) => Object.hasOwn(v, key));

function readBuckets(rows, field, expected, total) {
  if (!Array.isArray(rows) || rows.length !== expected.length) {
    throw new Error('Invalid Detection statistics');
  }
  let sum = 0;
  const result = rows.map((row, i) => {
    if (!exactKeys(row, [field, 'count']) || row[field] !== expected[i] || !count(row.count)) {
      throw new Error('Invalid Detection statistics');
    }
    sum += row.count;
    if (!Number.isSafeInteger(sum) || sum > total) throw new Error('Invalid Detection statistics');
    return { [field]: expected[i], count: row.count };
  });
  if (sum !== total) throw new Error('Invalid Detection statistics');
  return result;
}

export function readDetectionStatistics(value) {
  if (!exactKeys(value, ['total', 'by_rule', 'by_severity']) || !count(value.total)) {
    throw new Error('Invalid Detection statistics');
  }
  return {
    total: value.total,
    by_rule: readBuckets(value.by_rule, 'rule_id', RULE_BUCKETS, value.total),
    by_severity: readBuckets(value.by_severity, 'severity', SEVERITY_BUCKETS, value.total),
  };
}

export function sampleDetectionStatistics(records) {
  if (!Array.isArray(records) || records.some((row) => !isObject(row))) {
    throw new Error('Invalid sample Detection records');
  }
  const rules = new Map(RULE_BUCKETS.map((key) => [key, 0]));
  const levels = new Map(SEVERITY_BUCKETS.map((key) => [key, 0]));
  for (const row of records) {
    const rule = rules.has(row.rule_id) ? row.rule_id : 'other';
    const severity = levels.has(row.severity) ? row.severity : 'unknown';
    rules.set(rule, rules.get(rule) + 1);
    levels.set(severity, levels.get(severity) + 1);
  }
  return readDetectionStatistics({
    total: records.length,
    by_rule: [...rules].map(([rule_id, count]) => ({ rule_id, count })),
    by_severity: [...levels].map(([severity, count]) => ({ severity, count })),
  });
}

// Percentages use the total, not the largest bucket; zero total has no ratio.
export function detectionRatio(countValue, total) {
  return total > 0 ? countValue / total * 100 : null;
}
