// Same RAW-derived candidate from the previous CI step, not a separate seed or mocked API.
import assert from 'node:assert/strict';
import { readFile, unlink } from 'node:fs/promises';
import { join } from 'node:path';
import { chromium } from 'playwright';

const mode = process.argv[2] ?? 'raw';
if (!['raw', 'mapping', 'direct-child'].includes(mode) || process.argv.length > 3)
  throw new Error('Unexpected browser fixture mode');
const mappingMode = mode !== 'raw';
const privateMappingFields = ['mapping_preview_sha256', 'approval_sha256', 'process_evidence_sha256',
  'flow_evidence_sha256', 'lineage_evidence_sha256', 'socket_cookie', 'monotonic_ns',
  'start_ticks', 'network_namespace', 'pid_namespace', 'boot_id', 'witness_refs',
  'socket_ref', 'nat_ref', 'creation_ref', 'synthetic-independent-approval',
  'synthetic-ref-', 'tuple-ref', 'nat-ref', 'synthetic-birth',
  'connector_exec_serial', 'parent_exec_serial', 'child_exec_serial', 'parent_start_ticks', 'child_start_ticks'];

function sorted(values) { return [...values].sort(); }
function reasonProjection(reasons) {
  return reasons.map((r) => ({ ...r, event_ids: sorted(r.event_ids) }))
    .sort((a, b) => a.reason_id.localeCompare(b.reason_id));
}
function noPrivateFields(body) {
  const text = JSON.stringify(body);
  for (const field of ['binding_sha256', 'canonical_stage_records', 'canonical_recon_provenance',
    'raw_event', 'raw_ref', 'PRIVATE-', ...(mappingMode ? privateMappingFields : [])]) {
    assert.ok(!text.includes(field), 'Private field or value in response');
  }
}

async function run() {
  if (process.env.GITHUB_ACTIONS !== 'true' || process.env.RUN_EPHEMERAL_PG_API_TESTS !== '1'
    || !process.env.RUNNER_TEMP) {
    throw new Error('Refusing RAW browser test outside disposable CI');
  }
  const file = join(process.env.RUNNER_TEMP, mode === 'direct-child'
    ? 'capstone-ci-child-mapping-expectation.json' : mappingMode
    ? 'capstone-ci-mapping-workflow-expectation.json'
    : 'capstone-ci-raw-workflow-expectation.json');
  const expected = JSON.parse(await readFile(file, 'utf8'));
  const iid = expected.incident.incident_id;
  const endpoint = '/api/v1/incidents/' + encodeURIComponent(iid);
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
    const requests = [], errors = [];
    page.on('pageerror', (err) => errors.push(err.message));
    page.on('request', (req) => { if (req.url().includes('/api/v1/')) requests.push(req); });
    const responseFor = (path) => page.waitForResponse((res) => new URL(res.url()).pathname === path);
    await page.goto('http://127.0.0.1:5173', { waitUntil: 'networkidle' });
    const overview = page.getByTestId('local-results-preview');
    const lists = mappingMode ? ['/api/v1/detections', '/api/v1/incidents'].map(responseFor) : [];
    await overview.getByRole('button', { name: 'Load local results' }).click();
    for (const listResponse of await Promise.all(lists)) {
      assert.equal(listResponse.status(), 200);
      noPrivateFields(await listResponse.json());
    }
    await overview.getByText(`Local API · ${expected.total_detections} Detection findings`).waitFor();
    await overview.getByText(`Local API · ${expected.total_incidents} Incident candidates / records`).waitFor();
    const findings = overview.getByTestId('local-detection-list');
    for (const id of expected.detection_ids) await findings.getByText(id, { exact: true }).waitFor();
    const row = overview.getByTestId('local-incident-list').locator('li').filter({ hasText: iid });
    assert.equal(await row.count(), 1);
    assert.match(await row.innerText(), /7 Event\(s\) · 4 Detection\(s\)/);
    const detailWait = responseFor(endpoint);
    await row.getByRole('link', { name: 'View local detail' }).click();
    const response = await detailWait;
    assert.equal(response.status(), 200);
    const actual = await response.json();
    noPrivateFields(actual);
    for (const field of ['incident_id', 'status', 'severity', 'confidence', 'schema_version', 'title']) {
      assert.deepEqual(actual[field], expected.incident[field]);
    }
    assert.equal(actual.status, 'candidate');
    assert.equal(actual.confidence, null);
    assert.deepEqual(sorted(actual.event_ids), sorted(expected.incident.event_ids));
    assert.deepEqual(sorted(actual.detection_ids), sorted(expected.incident.detection_ids));
    assert.deepEqual(reasonProjection(actual.correlation_reasons),
      reasonProjection(expected.incident.correlation_reasons));
    for (const field of ['start_time', 'end_time']) {
      assert.equal(Date.parse(actual[field]), Date.parse(expected.incident[field]));
    }
    const detail = page.getByTestId('local-incident-detail');
    await detail.getByText('Candidate', { exact: true }).waitFor();
    await detail.getByText('Not scored', { exact: true }).waitFor();
    for (const title of ['Events (7)', 'Detections (4)', 'Correlation Reasons (3)']) {
      await detail.getByText(title, { exact: true }).waitFor();
    }
    for (const id of [...actual.event_ids, ...actual.detection_ids,
      ...actual.correlation_reasons.map((r) => r.reason_id)]) {
      await detail.getByText(id, { exact: true }).waitFor();
    }
    assert.equal(requests.filter((r) => r.url().includes('/attack-path')).length, 0);
    const timeWait = responseFor(endpoint + '/timeline');
    await detail.getByRole('button', { name: 'Timeline' }).click();
    const timeResponse = await timeWait;
    assert.equal(timeResponse.status(), 200);
    const timeBody = await timeResponse.json();
    noPrivateFields(timeBody);
    assert.deepEqual(timeBody.items.map((e) => ({
      event_id: e.event_id, event_category: e.event_category, observed_at: e.observed_at,
    })), expected.timeline);
    const timeline = detail.getByTestId('local-detail-timeline').locator('li');
    await timeline.last().waitFor();
    assert.equal(await timeline.count(), 7);
    for (const [i, item] of expected.timeline.entries()) {
      await timeline.nth(i).getByText(item.event_id, { exact: true }).waitFor();
      assert.equal(await timeline.nth(i).locator('time').getAttribute('datetime'), item.observed_at);
    }
    const pathWait = responseFor(endpoint + '/attack-path');
    await detail.getByRole('button', { name: 'Attack Path' }).click();
    const pathResponse = await pathWait;
    assert.equal(pathResponse.status(), 200);
    const graph = await pathResponse.json();
    noPrivateFields(graph);
    assert.deepEqual(graph, expected.graph);
    const panel = detail.getByTestId('local-attack-path');
    await panel.getByText(new RegExp(`${graph.nodes.length} referenced entities · ${graph.edges.length} recorded relationships`)).waitFor();
    const visualization = panel.getByTestId('local-attack-path-graph');
    await visualization.getByRole('heading', { name: 'Stored relationship graph' }).waitFor();
    const actualNodes = await visualization.getByTestId('graph-node').evaluateAll(items => items.map(el => el.getAttribute('data-node-id')));
    assert.deepEqual(sorted(actualNodes), sorted(graph.nodes.map(n => n.node_id)));
    const actualEdges = await visualization.getByTestId('graph-edge').evaluateAll(items => items.map(el => ({
      id: el.getAttribute('data-edge-id'), from: el.getAttribute('data-from'), to: el.getAttribute('data-to'),
      kind: el.getAttribute('data-kind'), dashed: el.querySelector('path[marker-end]').hasAttribute('stroke-dasharray'),
      arrow: Boolean(el.querySelector('path[marker-end]').getAttribute('marker-end')),
    })));
    for (const edge of graph.edges) {
      assert.deepEqual(actualEdges.find(e => e.id === edge.edge_id), {
        id: edge.edge_id, from: edge.from_node, to: edge.to_node, kind: edge.evidence_kind,
        dashed: edge.evidence_kind === 'inferred', arrow: true,
      });
    }
    assert.equal(actualEdges.length, graph.edges.length);
    const graphSelection = visualization.getByTestId('graph-selection');
    await visualization.getByTestId('graph-node').first().focus();
    await visualization.getByTestId('graph-node').first().press('Enter');
    assert.ok((await graphSelection.innerText()).includes(actualNodes[0]));
    const selectedIndex = actualEdges.findIndex(e => e.kind === 'inferred');
    assert.ok(selectedIndex >= 0);
    await visualization.getByLabel('Select relationship', { exact: true }).selectOption(String(selectedIndex + 1));
    const selected = graph.edges.find(e => e.edge_id === actualEdges[selectedIndex].id);
    const selectedText = await graphSelection.innerText();
    assert.ok(selectedText.includes(selected.edge_id) && selectedText.includes(selected.reason_id));
    for (const id of selected.event_ids) assert.ok(selectedText.includes(id));
    await visualization.getByRole('button', { name: 'Zoom in', exact: true }).click();
    assert.equal(await visualization.getByLabel('Graph zoom').innerText(), '125%');
    await visualization.getByRole('button', { name: 'Reset graph' }).click();
    assert.equal(await visualization.getByLabel('Graph zoom').innerText(), '100%');
    assert.match(await graphSelection.innerText(), /Select an entity/);
    const edges = panel.getByTestId('local-attack-path-edges');
    assert.equal(await edges.locator('li').count(), graph.edges.length);
    const inferred = graph.edges.filter((e) => e.evidence_kind === 'inferred');
    const observed = graph.edges.filter((e) => e.evidence_kind === 'observed');
    assert.equal(inferred.length, 3);
    assert.equal(await edges.getByText('Inferred', { exact: true }).count(), inferred.length);
    assert.equal(await edges.getByText('Observed', { exact: true }).count(), observed.length);
    const reasonMap = new Map(actual.correlation_reasons.map((r) => [r.reason_id, r.event_ids]));
    const relations = new Map(inferred.map((e) => [e.relation, e]));
    const rw = relations.get('candidate_recon_precedes_web');
    const wh = relations.get('candidate_web_precedes_host');
    const ho = relations.get('candidate_host_precedes_outbound');
    assert.ok(rw && wh && ho);
    assert.equal(rw.to_node, wh.from_node);
    assert.equal(wh.to_node, ho.from_node);
    for (const edge of graph.edges) {
      const edgeRow = edges.locator('li').filter({ hasText: edge.edge_id });
      assert.equal(await edgeRow.count(), 1);
      for (const id of edge.event_ids) assert.ok((await edgeRow.innerText()).includes(id));
      if (edge.evidence_kind === 'inferred') {
        assert.deepEqual(sorted(edge.event_ids), sorted(reasonMap.get(edge.reason_id)));
        await edgeRow.getByText(edge.reason_id, { exact: true }).waitFor();
      }
    }
    const visible = await detail.innerText();
    for (const marker of ['PRIVATE-', 'synthetic-host', '192.0.2.', '198.51.100.20',
      '/usr/bin/dash', ...(mode === 'direct-child' ? ['/usr/bin/curl'] : []), 'raw_event', 'record_locator', 'candidate_web_precedes_host',
      'candidate_host_precedes_outbound', 'Outbound flow observation (DET-004)',
      ...(mappingMode ? privateMappingFields : [])]) {
      assert.ok(!visible.includes(marker), 'Unexpected sensitive/free-text UI value');
    }
    assert.ok(requests.length > 0);
    assert.ok(requests.every((r) => r.method() === 'GET'));
    assert.ok(requests.every((r) => !r.url().endsWith('/evidence')));
    assert.deepEqual(errors, []);
    console.log('PASS: same synthetic ' + mode +
      '-derived Incident, exact Timeline and Attack Path in Chromium');
  } finally {
    await browser.close();
    await unlink(file);
  }
}

await run();
