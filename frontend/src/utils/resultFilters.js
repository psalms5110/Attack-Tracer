import { RULE_BUCKETS } from './detectionStatistics.js';
import { SEVERITY_LEVELS, getSeverityLabel } from './severity.js';

const definitions = {
  detections: [
    { key: 'rule_id', label: 'Rule', values: RULE_BUCKETS },
    { key: 'severity', label: 'Severity', values: SEVERITY_LEVELS },
  ],
  incidents: [
    { key: 'severity', label: 'Severity', values: [...SEVERITY_LEVELS, 'unknown'] },
    { key: 'status', label: 'Status', values: ['candidate', 'under_review', 'closed'] },
  ],
};
export function filterDefinitions(collection) {
  if (!Object.hasOwn(definitions, collection)) throw new Error('Unknown result collection');
  return definitions[collection];
}
export function filterLabel(key, value) {
  if (key === 'severity') return getSeverityLabel(value);
  if (key === 'rule_id') return value === 'other' ? 'Other rules' : value;
  return value === 'under_review' ? 'Under review' : value.charAt(0).toUpperCase() + value.slice(1);
}
export function validateResultFilters(collection, filters = {}) {
  const specs = filterDefinitions(collection);
  if (!filters || typeof filters !== 'object' || Array.isArray(filters)) throw new Error('Invalid filters');
  const result = {};
  for (const key of Object.keys(filters)) {
    const spec = specs.find(item => item.key === key);
    if (!spec || !spec.values.includes(filters[key])) throw new Error('Invalid result filter');
  }
  for (const { key } of specs) if (Object.hasOwn(filters, key)) result[key] = filters[key];
  return result;
}
export function readResultFilters(collection, search) {
  const params = new URLSearchParams(search);
  const filters = {};
  for (const { key } of filterDefinitions(collection)) {
    const values = params.getAll(key);
    if (values.length > 1) throw new Error('Duplicate result filter');
    if (values.length === 1) filters[key] = values[0];
  }
  return validateResultFilters(collection, filters);
}
export function resultQuery(collection, limit, offset, filters) {
  const query = new URLSearchParams({ limit: String(limit), offset: String(offset) });
  for (const [key, value] of Object.entries(validateResultFilters(collection, filters))) query.set(key, value);
  return query.toString();
}
export function matchesResultFilters(collection, record, filters) {
  return Object.entries(validateResultFilters(collection, filters)).every(([key, value]) => {
    if (key === 'rule_id' && value === 'other') return !RULE_BUCKETS.slice(0, -1).includes(record.rule_id);
    if (key === 'severity' && value === 'unknown') return record.severity === null;
    return record[key] === value;
  });
}
