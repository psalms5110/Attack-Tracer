// Full generated Scenario B, live API only. No mocked responses.
// Existing fixed fixture and Recon-Web browser regressions run first.
import assert from 'node:assert/strict';
import { chromium } from 'playwright';

const origin = 'http://127.0.0.1:5173';
const chronological = ['flow_1', 'flow_2', 'flow_3', 'flow_4', 'web_s', 'web_n',
  'synthetic_host_01', 'synthetic_outbound_01'];

async function run() {
  if (process.env.GITHUB_ACTIONS !== 'true'
    || process.env.RUN_EPHEMERAL_PG_API_TESTS !== '1') {
    throw new Error('Refusing browser test outside disposable CI');
  }
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
    const errors = [];
    const requests = [];
    page.on('pageerror', (error) => errors.push(error.message));
    page.on('request', (request) => {
      if (request.url().includes('/api/v1/')) requests.push(request);
    });
    await page.goto(origin, { waitUntil: 'networkidle' });
    const sampleStats = page.getByTestId('detection-statistics');
    await sampleStats.waitFor();
    assert.equal(await sampleStats.getAttribute('data-total'), '1');
    assert.equal(requests.filter(r => r.url().endsWith('/statistics/detections')).length, 0);
    const overview = page.getByTestId('local-results-preview');
    await overview.getByRole('button', { name: 'Load local results' }).click();
    await overview.getByText('Local API · 7 Detection findings').waitFor();
    await overview.getByText('Local API · 3 Incident candidates / records').waitFor();
    const findings = overview.getByTestId('local-detection-list');
    for (const rule of ['DET-001', 'DET-003', 'DET-004']) {
      await findings.getByText(rule, { exact: true }).waitFor();
    }
    assert.equal(await findings.getByText('DET-002', { exact: true }).count(), 2);
    const incidents = overview.getByTestId('local-incident-list');
    const partial = incidents.locator('li').filter({ hasText: '6 Event(s) · 3 Detection(s)' });
    const full = incidents.locator('li').filter({ hasText: '8 Event(s) · 5 Detection(s)' });
    assert.equal(await partial.count(), 1);
    assert.equal(await full.count(), 1);
    assert.match(await full.innerText(), /4 Correlation Reason/);
    const detailResponse = page.waitForResponse((response) =>
      /\/api\/v1\/incidents\/[^/?]+$/.test(response.url()));
    await full.getByRole('link', { name: 'View local detail' }).click();
    const response = await detailResponse;
    assert.equal(response.status(), 200);
    const incident = await response.json();
    assert.equal(incident.status, 'candidate');
    assert.equal(incident.severity, null);
    assert.equal(incident.confidence, null);
    assert.equal(incident.correlation_reasons.length, 4);
    assert.deepEqual([...incident.event_ids].sort(), [...chronological].sort());
    const detail = page.getByTestId('local-incident-detail');
    await detail.getByText('Correlation Reasons (4)', { exact: true }).waitFor();
    await detail.getByText('Detections (5)', { exact: true }).waitFor();
    await detail.getByText('Events (8)', { exact: true }).waitFor();
    await detail.getByText('Candidate', { exact: true }).waitFor();
    await detail.getByText('Not scored', { exact: true }).waitFor();
    for (const id of chronological) await detail.getByText(id, { exact: true }).waitFor();
    for (const reason of incident.correlation_reasons) {
      await detail.getByText(reason.reason_id, { exact: true }).waitFor();
    }
    await detail.getByTestId('controlled-incident-title').getByText('Review candidate: Recon, Web, Host and Outbound observations', { exact: true }).waitFor();
    const explanations = detail.getByTestId('controlled-correlation-reason');
    assert.equal(await explanations.count(), 4);
    for (const text of await explanations.allTextContents()) assert.match(text, /Stored rationale:/);
    assert.equal(requests.filter((r) => r.url().includes('/attack-path')).length, 0);

    const timelineResponse = page.waitForResponse((r) =>
      r.url().endsWith('/incidents/' + incident.incident_id + '/timeline'));
    await detail.getByRole('button', { name: 'Timeline' }).click();
    const timelineHttp = await timelineResponse;
    assert.equal(timelineHttp.status(), 200);
    const timelineBody = await timelineHttp.json();
    assert.deepEqual(timelineBody.items.map((item) => item.event_id), chronological);
    const timeline = detail.getByTestId('local-detail-timeline');
    await timeline.locator('li').last().waitFor();
    assert.equal(await timeline.locator('li').count(), 8);
    for (const [i, id] of chronological.entries()) {
      const row = timeline.locator('li').nth(i);
      await row.getByText(id, { exact: true }).waitFor();
      assert.equal(await row.locator('time').getAttribute('datetime'), timelineBody.items[i].observed_at);
    }
    assert.equal(requests.filter((r) => r.url().includes('/attack-path')).length, 0);

    const pathResponse = page.waitForResponse((r) =>
      r.url().endsWith('/incidents/' + incident.incident_id + '/attack-path'));
    await detail.getByRole('button', { name: 'Attack Path' }).click();
    const pathHttp = await pathResponse;
    assert.equal(pathHttp.status(), 200);
    const graph = await pathHttp.json();
    assert.equal(graph.incident_id, incident.incident_id);
    assert.equal(graph.nodes.length, 9);
    assert.equal(graph.edges.length, 11);
    assert.equal(graph.nodes.filter((node) => node.entity_type === 'host').length, 1);
    const observed = graph.edges.filter((e) => e.evidence_kind === 'observed');
    const inferred = graph.edges.filter((e) => e.evidence_kind === 'inferred');
    assert.equal(observed.length, 8);
    assert.equal(inferred.length, 3);
    const relations = new Map(inferred.map((e) => [e.relation, e]));
    const rw = relations.get('candidate_recon_precedes_web');
    const wh = relations.get('candidate_web_precedes_host');
    const ho = relations.get('candidate_host_precedes_outbound');
    assert.ok(rw && wh && ho);
    assert.equal(rw.to_node, wh.from_node);
    assert.equal(wh.to_node, ho.from_node);
    const reasonMap = new Map(incident.correlation_reasons.map((r) => [r.reason_id, r.event_ids]));
    const panel = detail.getByTestId('local-attack-path');
    await panel.getByText(/9 referenced entities · 11 recorded relationships/).waitFor();
    const edges = panel.getByTestId('local-attack-path-edges');
    assert.equal(await edges.locator('li').count(), 11);
    assert.equal(await edges.getByText('Observed', { exact: true }).count(), 8);
    assert.equal(await edges.getByText('Inferred', { exact: true }).count(), 3);
    for (const label of ['Recon / Web association (inferred)', 'Web / Host association (inferred)', 'Host / Outbound association (inferred)']) {
      await edges.getByTestId('controlled-path-relation').filter({ hasText: label }).waitFor();
    }
    for (const edge of inferred) {
      assert.deepEqual([...edge.event_ids].sort(), [...reasonMap.get(edge.reason_id)].sort());
      const row = edges.locator('li').filter({ hasText: edge.edge_id });
      assert.equal(await row.count(), 1);
      await row.getByText(edge.reason_id, { exact: true }).waitFor();
      const text = await row.innerText();
      for (const id of edge.event_ids) assert.ok(text.includes(id));
    }
    const visible = await detail.innerText();
    for (const forbidden of ['PRIVATE-', 'synthetic-private', '192.0.2.', '198.51.100.20',
      'record_locator', 'raw_event', '/usr/bin/dash', 'candidate_web_precedes_host',
      'candidate_host_precedes_outbound', 'Outbound flow observation (DET-004)',
      'Host process execution observation (DET-003)']) {
      assert.ok(!visible.includes(forbidden), 'Unexpected private/free-text display field');
    }

    // Both candidates remain accessible. Verify navigation back to the
    // existing partial record, not a stale full graph or sample detail.
    await detail.getByRole('link', { name: /Dashboard/ }).click();
    await page.getByTestId('local-dashboard').waitFor();
    assert.match(page.url(), /source=local/);
    const charts = page.getByTestId('local-detection-statistics').getByTestId('detection-statistics');
    await charts.waitFor();
    // Compare the real API-backed charts with the complete seven-record fixture,
    // using a separate list read, not the statistics endpoint as its own oracle.
    const listHttp = await page.request.get(origin + '/api/v1/detections?limit=100&offset=0');
    assert.equal(listHttp.status(), 200);
    const list = await listHttp.json();
    assert.equal(list.total, 7);
    assert.equal(list.items.length, list.total);
    assert.equal(await charts.getAttribute('data-total'), String(list.total));
    for (const [testId, field, keys, fallback] of [
      ['detection-rule-distribution', 'rule_id', ['DET-001', 'DET-002', 'DET-003', 'DET-004', 'other'], 'other'],
      ['detection-severity-distribution', 'severity', ['informational', 'low', 'medium', 'high', 'critical', 'unknown'], 'unknown'],
    ]) {
      const expected = new Map(keys.map(key => [key, 0]));
      for (const record of list.items) {
        const key = expected.has(record[field]) ? record[field] : fallback;
        expected.set(key, expected.get(key) + 1);
      }
      const rows = await charts.getByTestId(testId).getByTestId('detection-stat-bucket').evaluateAll(
        elements => elements.map(el => [el.getAttribute('data-bucket'), Number(el.getAttribute('data-count'))]),
      );
      assert.deepEqual(rows, [...expected]);
    }
    assert.ok(requests.some(r => r.url().endsWith('/statistics/detections')));
    console.log('PASS: Local Dashboard Rule/Severity counts match all stored Detection records; Sample stays separate');
    // Real SQL filter, not just a frontend slice. Verify chart navigation,
    // matching rows, refresh, and the AND-combination with an empty result.
    await charts.getByRole('link', { name: 'DET-002: open filtered detections' }).click();
    assert.equal(new URL(page.url()).searchParams.get('rule_id'), 'DET-002');
    assert.equal(new URL(page.url()).searchParams.get('source'), 'local');
    const filtered = page.getByTestId('local-detection-table');
    await filtered.locator('tbody tr').first().waitFor();
    assert.equal(await filtered.locator('tbody tr').count(), list.items.filter(x => x.rule_id === 'DET-002').length);
    await page.reload();
    await filtered.locator('tbody tr').first().waitFor();
    assert.equal(await page.getByLabel('Rule filter').inputValue(), 'DET-002');
    const absent = ['informational', 'low', 'medium', 'high', 'critical'].find(
      severity => !list.items.some(x => x.rule_id === 'DET-002' && x.severity === severity));
    assert.ok(absent);
    await page.getByLabel('Severity filter').selectOption(absent);
    await page.getByText('No detections found.', { exact: true }).waitFor();
    await page.getByRole('button', { name: 'Clear filters' }).click();
    await filtered.locator('tbody tr').first().waitFor();
    assert.equal(await filtered.locator('tbody tr').count(), list.total);
    const recon = list.items.find(x => x.rule_id === 'DET-001');
    assert.ok(recon);
    await page.goto(origin + '/detections/' + encodeURIComponent(recon.detection_id) + '?source=local');
    const basis = page.getByTestId('controlled-detection-basis');
    await basis.waitFor();
    assert.match(await basis.innerText(), /Distinct ports:/);
    await page.goto(origin + '/incidents?source=local&severity=unknown&status=candidate');
    const incidentTable = page.getByTestId('local-incident-table');
    await incidentTable.locator('tbody tr').first().waitFor();
    assert.equal(await page.getByLabel('Severity filter').inputValue(), 'unknown');
    const expectedIncidents = await page.request.get(origin + '/api/v1/incidents?limit=100&severity=unknown&status=candidate');
    assert.equal(expectedIncidents.status(), 200);
    assert.equal(await incidentTable.locator('tbody tr').count(), (await expectedIncidents.json()).total);
    await page.goto(origin + '/?source=local');
    await page.getByTestId('local-dashboard').waitFor();
    console.log('PASS: Local chart links, combined filters, refresh and reset');
    await page.getByRole('group', { name: 'Data mode' }).getByRole('button', { name: 'Sample', exact: true }).click();
    await overview.getByRole('button', { name: 'Load local results' }).click();
    await overview.getByText('Local API · 3 Incident candidates / records').waitFor();
    await partial.getByRole('link', { name: 'View local detail' }).click();
    await detail.getByText('Correlation Reasons (2)', { exact: true }).waitFor();
    await detail.getByText('Events (6)', { exact: true }).waitFor();
    assert.equal(await detail.getByText('synthetic_host_01', { exact: true }).count(), 0);
    for (const reason of incident.correlation_reasons) {
      assert.equal(await detail.getByText(reason.reason_id, { exact: true }).count(), 0);
    }
    assert.ok(requests.length > 0);
    assert.ok(requests.every((r) => r.method() === 'GET'));
    assert.ok(requests.every((r) => !r.url().endsWith('/evidence')));
    assert.deepEqual(errors, []);
    console.log('PASS: full synthetic Scenario B live Incident, chronological Timeline and evidence references');
  } finally {
    await browser.close();
  }
}

await run();
