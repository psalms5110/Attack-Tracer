import { fetchIncidentsPage } from './resultsApi.js';
import { filterDefinitions, filterLabel, readResultFilters } from './resultFilters.js';

// Dashboard Incident Records breakdown. There is no Incident statistics API,
// so each status total comes from the existing filtered list API with
// limit=1 (the same pattern as the Log Source totals). Status values and
// filter objects come from the shared filter definitions, so the requests are
// exactly what the Incidents page would send. Any failure fails the whole
// breakdown; a partial count is never shown.
// `fetchPage` is injectable for tests only; callers use the default.
export async function fetchIncidentStatusCounts({ signal, fetchPage = fetchIncidentsPage } = {}) {
  const definition = filterDefinitions('incidents').find((d) => d.key === 'status');
  if (!definition) throw new Error('Incident status filter is not defined');
  return Promise.all(definition.values.map(async (value) => {
    const filters = readResultFilters('incidents', new URLSearchParams({ status: value }));
    const page = await fetchPage({ limit: 1, offset: 0, filters, signal });
    if (!Number.isSafeInteger(page?.total) || page.total < 0) {
      throw new Error('Invalid Incident status total');
    }
    return { status: value, label: filterLabel('status', value), count: page.total };
  }));
}
