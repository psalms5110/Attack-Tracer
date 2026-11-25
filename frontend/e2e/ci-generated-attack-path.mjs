// Actual generated graph: Detection -> PostgreSQL -> FastAPI -> Vite -> Chromium.
// No mocked responses in this test. The independent earlier regression covers
// fixed fixtures, 404/503 and retry. Run only after the appended synthetic seed.
import assert from 'node:assert/strict';
import { chromium } from 'playwright';

const origin = 'http://127.0.0.1:5173';
const eventIds = ['flow_1', 'flow_2', 'flow_3', 'flow_4', 'web_n', 'web_s'];

async function run() {
  if (process.env.GITHUB_ACTIONS !== 'true'
    || process.env.RUN_EPHEMERAL_PG_API_TESTS !== '1') {
    throw new Error('Refusing browser test outside disposable CI');
  }
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
    const errors = [];
    const pathRequests = [];
    page.on('pageerror', (error) => errors.push(error.message));
    page.on('request', (request) => {
      if (request.url().includes('/attack-path')) pathRequests.push(request);
    });
    await page.goto(origin, { waitUntil: 'networkidle' });
    const preview = page.getByTestId('local-results-preview');
    await preview.getByRole('button', { name: 'Load local results' }).click();
    await preview.getByText('Local API · 5 Detection findings').waitFor();
    await preview.getByText('Local API · 2 Incident candidates / records').waitFor();
    const row = preview.getByTestId('local-incident-list').locator('li').filter({
      hasText: '6 Event(s) · 3 Detection(s)',
    });
    assert.equal(await row.count(), 1, 'Expected one generated candidate');
    await row.getByRole('link', { name: 'View local detail' }).click();
    const detail = page.getByTestId('local-incident-detail');
    await detail.getByText('Correlation Reasons (2)').waitFor();
    await detail.getByText('Detections (3)', { exact: true }).waitFor();
    await detail.getByText('Events (6)', { exact: true }).waitFor();
    for (const id of eventIds) await detail.getByText(id, { exact: true }).waitFor();

    await detail.getByRole('button', { name: 'Timeline' }).click();
    const timeline = detail.getByTestId('local-detail-timeline');
    await timeline.locator('li').first().waitFor();
    assert.equal(await timeline.locator('li').count(), 6);
    assert.equal(pathRequests.length, 0, 'Graph requested before explicit tab selection');

    const responsePromise = page.waitForResponse((response) =>
      response.url().includes('/api/v1/incidents/') && response.url().endsWith('/attack-path'));
    await detail.getByRole('button', { name: 'Attack Path' }).click();
    const response = await responsePromise;
    assert.equal(response.status(), 200);
    const graph = await response.json();
    assert.equal(graph.nodes.length, 5);
    assert.equal(graph.edges.length, 6);
    assert.equal(graph.nodes.filter((node) => node.entity_type === 'activity').length, 3);
    assert.equal(graph.edges.filter((edge) => edge.evidence_kind === 'observed').length, 5);
    const inferred = graph.edges.filter((edge) => edge.evidence_kind === 'inferred');
    assert.equal(inferred.length, 1);
    assert.deepEqual([...inferred[0].event_ids].sort(), ['flow_1', 'flow_2', 'flow_3', 'flow_4', 'web_s']);
    const panel = detail.getByTestId('local-attack-path');
    await panel.getByText(/5 referenced entities · 6 recorded relationships/).waitFor();
    const edges = panel.getByTestId('local-attack-path-edges');
    assert.equal(await edges.locator('li').count(), 6);
    assert.equal(await edges.getByText('Observed', { exact: true }).count(), 5);
    assert.equal(await edges.getByText('Inferred', { exact: true }).count(), 1);
    const inferredRow = edges.locator('li').filter({ has: page.getByText('Inferred', { exact: true }) });
    // Use the unique edge ID to verify the UI's actual Reason and Event list.
    const matchingEdge = edges.locator('li').filter({ hasText: inferred[0].edge_id });
    assert.equal(await matchingEdge.count(), 1);
    await matchingEdge.getByText(inferred[0].reason_id, { exact: true }).waitFor();
    const text = await matchingEdge.innerText();
    for (const id of inferred[0].event_ids) assert.ok(text.includes(id));
    assert.equal(await inferredRow.count(), 1);
    const visible = await panel.innerText();
    assert.match(visible, /activity/i);
    for (const secret of ['192.0.2.10', '192.0.2.20', 'id=1%27',
      'private_test_only', 'synthetic_run_1', 'record_locator', 'raw_event',
      'candidate_recon_precedes_web', 'Network flow group (DET-001)']) {
      assert.ok(!visible.includes(secret), 'Unexpected graph display field');
    }
    assert.ok(pathRequests.length >= 1);
    assert.ok(pathRequests.every((request) => request.method() === 'GET'));
    assert.deepEqual(errors, []);
    console.log('PASS: generated candidate, timeline and evidence-bound graph rendered through live API');
  } finally {
    await browser.close();
  }
}

await run();
