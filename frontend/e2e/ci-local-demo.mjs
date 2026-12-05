// Standalone Compose smoke; generated synthetic fixture only.
import assert from 'node:assert/strict';
import { chromium } from 'playwright';
const origin = 'http://127.0.0.1:18080';
const browser = await chromium.launch({ headless: true });
try {
  const page = await browser.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  const get = async path => {
    const response = await page.request.get(origin + path);
    assert.equal(response.status(), 200);
    assert.equal(response.headers()['cache-control'], 'no-store');
    return response.json();
  };
  const events = await get('/api/v1/events?limit=100');
  const detections = await get('/api/v1/detections?limit=100');
  const incidents = await get('/api/v1/incidents?limit=100');
  assert.deepEqual([events.total, detections.total, incidents.total], [8, 5, 1]);
  const incident = incidents.items[0];
  assert.equal(incident.status, 'candidate');
  const graph = await get('/api/v1/incidents/' + incident.incident_id + '/attack-path');
  assert.deepEqual([graph.nodes.length, graph.edges.length], [9, 11]);
  await page.goto(origin + '/?source=local');
  const charts = page.getByTestId('local-detection-statistics').getByTestId('detection-statistics');
  await charts.waitFor();
  assert.equal(await charts.getAttribute('data-total'), '5');
  await charts.getByRole('link', { name: 'DET-002: open filtered detections' }).click();
  const table = page.getByTestId('local-detection-table');
  await table.locator('tbody tr').first().waitFor();
  assert.equal(await table.locator('tbody tr').count(), 2);
  await page.goto(origin + '/incidents/' + incident.incident_id + '?source=local&tab=path');
  const panel = page.getByTestId('local-attack-path');
  await panel.getByTestId('local-attack-path-graph').waitFor();
  assert.equal(await panel.getByTestId('graph-node').count(), 9);
  assert.equal(await panel.getByTestId('graph-edge').count(), 11);
  await page.reload();
  await panel.getByTestId('local-attack-path-graph').waitFor();
  await page.goto(origin + '/events/web_n?source=local');
  const detail = page.getByTestId('local-event-detail');
  await detail.getByTestId('controlled-event-action').waitFor();
  assert.equal(await detail.getByTestId('controlled-http-method').innerText(), 'GET');
  assert.equal(await detail.getByTestId('controlled-http-status').innerText(), '200');
  await detail.getByRole('button', { name: 'Load evidence metadata' }).click();
  await detail.getByText('Raw reference exists', { exact: true }).waitFor();
  const gated = await page.request.get(origin + '/api/v1/events/web_n/evidence');
  assert.equal(gated.status(), 503);
  assert.deepEqual(errors, []);
  console.log('PASS: Compose synthetic DB/API/SPA, chart drill-down, graph, deep-link reload and metadata gate');
} finally {
  await browser.close();
}
