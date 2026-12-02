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
  // Phase 13: verify actual per-Reason membership rather than matching the
  // separate Incident-level Events list. The fixture is synthetic.
  const incidentApi = '/api/v1/incidents/' + encodeURIComponent(incident.incident_id);
  const incidentUrl = origin + '/incidents/' + encodeURIComponent(incident.incident_id) + '?source=local';
  const stored = await get(incidentApi);
  assert.equal(stored.correlation_reasons.length, 4);
  await page.goto(incidentUrl);
  const incidentDetail = page.getByTestId('local-incident-detail');
  const reasons = incidentDetail.getByRole('heading', { name: 'Correlation Reasons (4)', exact: true }).locator('..');
  await reasons.waitFor();
  assert.equal(await reasons.locator('li').count(), stored.correlation_reasons.length);
  for (const reason of stored.correlation_reasons) {
    const row = reasons.locator('li').filter({ has: page.getByText(reason.reason_id, { exact: true }) });
    assert.equal(await row.count(), 1);
    const links = row.getByRole('link');
    assert.equal(await links.count(), reason.event_ids.length);
    const actual = await links.evaluateAll(nodes => nodes.map(node => node.getAttribute('href')));
    assert.deepEqual(actual, reason.event_ids.map(id => '/events/' + encodeURIComponent(id) + '?source=local'));
    for (const id of reason.event_ids) assert.ok(stored.event_ids.includes(id));
  }
  const first = stored.correlation_reasons[0];
  const selected = first.event_ids[0];
  await reasons.locator('li').filter({ has: page.getByText(first.reason_id, { exact: true }) })
    .getByRole('link', { name: '↳ ' + selected, exact: true }).click();
  assert.equal(page.url(), origin + '/events/' + encodeURIComponent(selected) + '?source=local');
  const linkedEvent = page.getByTestId('local-event-detail');
  await linkedEvent.getByTestId('controlled-event-action').waitFor();
  await linkedEvent.getByText(selected, { exact: true }).waitFor();
  await page.goBack();
  await reasons.waitFor();
  assert.equal(page.url(), incidentUrl);

  // Browser-only fault injection: reject a reason outside the Incident
  // membership. This does not modify PostgreSQL or the actual API response.
  const invalid = structuredClone(stored);
  invalid.correlation_reasons[0].event_ids = ['ci-unrelated-event'];
  await page.route('**' + incidentApi, route => route.fulfill({ status: 200, json: invalid }), { times: 1 });
  await page.reload();
  const incidentError = incidentDetail.getByRole('alert').filter({ hasText: 'Local Incident API is unavailable, the record was not found, or its response is invalid. No sample data substituted.' });
  await incidentError.waitFor();
  assert.equal(await reasons.count(), 0);
  assert.equal(await incidentDetail.getByText('ci-unrelated-event', { exact: true }).count(), 0);
  await incidentDetail.getByRole('button', { name: 'Try again', exact: true }).click();
  await reasons.waitFor();
  assert.equal(await reasons.locator('li').count(), 4);
  console.log('PASS: Reason-specific Event links, Local mode, back navigation, invalid membership and retry');
  await page.goto(origin + '/incidents/' + incident.incident_id + '?source=local&tab=path');
  const panel = page.getByTestId('local-attack-path');
  await panel.getByTestId('local-attack-path-graph').waitFor();
  assert.equal(await panel.getByTestId('graph-node').count(), 9);
  assert.equal(await panel.getByTestId('graph-edge').count(), 11);
  await page.reload();
  await panel.getByTestId('local-attack-path-graph').waitFor();
  // Phase 14: exercise real graph keyboard controls, then a bounded
  // browser-only synthetic size fixture. No writes to DB or API.
  const graphView = panel.getByTestId('local-attack-path-graph');
  const zoomOut = graphView.getByRole('button', {name:'Zoom out'});
  const zoomIn = graphView.getByRole('button', {name:'Zoom in'});
  const reset = graphView.getByRole('button', {name:'Reset graph'});
  await zoomOut.focus();
  await page.keyboard.press('Tab');
  assert.equal(await zoomIn.evaluate(el => el === document.activeElement), true);
  await page.keyboard.press('Enter');
  assert.equal(await graphView.getByLabel('Graph zoom').innerText(), '125%');
  const firstNode = graphView.getByTestId('graph-node').first();
  await firstNode.focus();
  await page.keyboard.press('Space');
  assert.equal(await firstNode.getAttribute('aria-pressed'), 'true');
  const selection = graphView.getByTestId('graph-selection');
  assert.match(await selection.innerText(), /Entity reference:/);
  const firstEdge = graphView.getByTestId('graph-edge').first();
  await firstEdge.focus();
  await page.keyboard.press('Enter');
  assert.equal(await firstEdge.getAttribute('aria-pressed'), 'true');
  const edgeId = await firstEdge.getAttribute('data-edge-id');
  const selectedEdge = graph.edges.find(e => e.edge_id === edgeId);
  assert.ok(selectedEdge);
  assert.deepEqual(await selection.getByRole('link').evaluateAll(nodes => nodes.map(n => n.getAttribute('href'))),
    selectedEdge.event_ids.map(id => '/events/' + encodeURIComponent(id) + '?source=local'));
  await reset.focus();
  await page.keyboard.press('Enter');
  assert.equal(await graphView.getByLabel('Graph zoom').innerText(), '100%');
  assert.equal(await firstEdge.getAttribute('aria-pressed'), 'false');
  assert.match(await selection.innerText(), /Select an entity or relationship/);

  await page.setViewportSize({width:1024,height:768});
  const graphApi = incidentApi + '/attack-path';
  const makeGraph = (count, edgeCount) => {
    const nodes = Array.from({length:count}, (_, i) => ({
      node_id:'ci-scale-node-' + i, entity_type:'activity', label:'PRIVATE-SCALE-LABEL',
    }));
    const edges = Array.from({length:edgeCount}, (_, i) => ({
      edge_id:'ci-scale-edge-' + i, from_node:nodes[i % count].node_id,
      to_node:nodes[(i+1) % count].node_id, relation:'PRIVATE-SCALE-RELATION',
      evidence_kind:'observed', event_ids:[stored.event_ids[0]], reason_id:null,
    }));
    return {incident_id:stored.incident_id, nodes, edges};
  };
  let fixture = makeGraph(60,120);
  const graphHandler = route => route.fulfill({status:200,json:fixture});
  await page.route('**' + graphApi, graphHandler);
  await page.reload();
  await graphView.waitFor();
  assert.equal(await graphView.getByTestId('graph-node').count(),60);
  assert.equal(await graphView.getByTestId('graph-edge').count(),120);
  assert.equal(await panel.getByTestId('local-attack-path-edges').locator('li').count(),120);
  fixture = makeGraph(61,121);
  await page.reload();
  await panel.getByTestId('attack-graph-unavailable').waitFor();
  assert.equal(await graphView.count(),0);
  assert.equal(await panel.getByTestId('local-attack-path-edges').locator('li').count(),121);
  assert.ok(!(await panel.innerText()).includes('PRIVATE-SCALE-'));
  await page.unroute('**' + graphApi, graphHandler);
  await page.reload();
  await graphView.waitFor();
  assert.equal(await graphView.getByTestId('graph-node').count(),9);
  assert.equal(await graphView.getByTestId('graph-edge').count(),11);
  console.log('PASS: keyboard graph zoom/selection/reset, 60/120 and oversized list fallback');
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
