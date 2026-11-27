// Browser E2E for the opt-in local Detection / Incident / Timeline preview.
// CI runner uses disposable PostgreSQL with fabricated records; never a Lab DB.
import assert from 'node:assert/strict';
import { chromium } from 'playwright';

const origin = 'http://127.0.0.1:5173';
const resultsPattern = /\/api\/v1\/(?:detections|incidents)(?:\/|\?)/;
const pagesPattern = /\/api\/v1\/(?:detections|incidents)\?/;

async function run() {
  if (process.env.GITHUB_ACTIONS !== 'true'
    || process.env.RUN_EPHEMERAL_PG_API_TESTS !== '1') {
    throw new Error('Refusing browser integration outside disposable CI');
  }

  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
    const pageErrors = [];
    const requests = [];
    page.on('pageerror', (error) => pageErrors.push(error.message));
    page.on('request', (request) => {
      if (resultsPattern.test(request.url())) requests.push(request.url());
    });

    await page.goto(origin, { waitUntil: 'networkidle' });
    const preview = page.getByTestId('local-results-preview');
    await preview.getByRole('heading', { name: 'Local Detection / Incident API Preview' }).waitFor();
    assert.equal(requests.length, 0, 'Local Results API was requested without opt-in');
    await preview.getByText('Not connected. Click to request local Detection and Incident summaries.').waitFor();
    console.log('PASS: No Detection / Incident requests until opt-in');

    await preview.getByRole('button', { name: 'Load local results' }).click();
    await preview.getByText('Local API · 2 Detection findings').waitFor();
    await preview.getByText('Local API · 1 Incident candidates / records').waitFor();
    assert.equal(await preview.getByTestId('local-detection-list').locator('li').count(), 2);
    assert.equal(await preview.getByTestId('local-incident-list').locator('li').count(), 1);
    await preview.getByText('ci_browser_incident_01').waitFor();
    await preview.getByText('Status: candidate').waitFor();
    assert.ok(requests.some((url) => url.includes('/api/v1/detections?')));
    assert.ok(requests.some((url) => url.includes('/api/v1/incidents?')));
    assert.ok(!((await preview.innerText()).includes('Fabricated same-request relationship')),
      'API reason description leaked into display');
    console.log('PASS: Chromium renders fabricated DB Detection 2 and Incident 1 without raw reasons');

    await preview.getByRole('button', { name: 'View timeline' }).click();
    await preview.getByText('2 Timeline events').waitFor();
    assert.equal(await preview.getByTestId('local-timeline-list').locator('li').count(), 2);
    assert.match(await preview.getByTestId('local-timeline-list').innerText(), /ci_browser_event_21/);
    assert.match(await preview.getByTestId('local-timeline-list').innerText(), /ci_browser_event_25/);
    assert.ok(requests.some((url) => url.includes('/api/v1/incidents/ci_browser_incident_01/timeline')));
    console.log('PASS: Incident Timeline contains the two persisted referenced Events');

    // The live Incident detail is an explicit route from the loaded preview,
    // not an implicit replacement for sample /incidents/:id pages.
    await preview.getByRole('link', { name: 'View local detail' }).click();
    const detail = page.getByTestId('local-incident-detail');
    await detail.getByRole('heading', { name: 'Local Incident Detail' }).waitFor();
    await detail.getByText('ci_browser_incident_01').waitFor();
    assert.match(page.url(), /\/incidents\/ci_browser_incident_01\?source=local/);
    await detail.getByText('Correlation Reasons (1)').waitFor();
    assert.ok(!((await detail.innerText()).includes('Fabricated same-request relationship')),
      'Free-text correlation reason leaked in local detail');
    assert.ok(!((await detail.innerText()).includes('PRIVATE-')),
      'Private fields leaked in local detail');
    assert.ok(requests.some((url) => url.endsWith('/api/v1/incidents/ci_browser_incident_01')),
      'Real Incident detail API request was not made');
    await detail.getByRole('button', { name: 'Timeline' }).click();
    await detail.getByTestId('local-detail-timeline').locator('li').first().waitFor();
    assert.equal(await detail.getByTestId('local-detail-timeline').locator('li').count(), 2);
    await detail.getByRole('button', { name: 'Attack Path' }).click();
    const pathPanel = detail.getByTestId('local-attack-path');
    const edges = pathPanel.getByTestId('local-attack-path-edges');
    await edges.locator('li').first().waitFor();
    assert.equal(await edges.locator('li').count(), 2);
    await edges.getByText('Observed', { exact: true }).waitFor();
    await edges.getByText('Inferred', { exact: true }).waitFor();
    await edges.getByText('ci_browser_reason_01').waitFor();
    assert.ok(requests.some((url) =>
      url.endsWith('/api/v1/incidents/ci_browser_incident_01/attack-path')),
    'Stored Attack Path was not requested from FastAPI');
    const visiblePath = await pathPanel.innerText();
    assert.ok(!visiblePath.includes('PRIVATE-'),
      'Untrusted Backend entity label or relation leaked into local Attack Path');
    assert.ok(!visiblePath.includes('Synthetic browser E2E candidate'),
      'Backend free-text title leaked into path');
    console.log('PASS: Local Attack Path displays stored Observed/Inferred edges, safe references');

    await detail.getByRole('button', { name: 'Overview' }).click();
    const pathPattern = /\/api\/v1\/incidents\/ci_browser_incident_01\/attack-path$/;
    await page.route(pathPattern, (route) => route.fulfill({
      status: 404, contentType: 'application/json',
      body: JSON.stringify({ error: { message: 'PRIVATE-MISSING-PATH' } }),
    }));
    await detail.getByRole('button', { name: 'Attack Path' }).click();
    await pathPanel.getByText('No Attack Path has been stored for this Incident.').waitFor();
    assert.equal(await pathPanel.getByTestId('local-attack-path-graph').count(), 0);
    await page.unroute(pathPattern);
    await detail.getByRole('button', { name: 'Overview' }).click();

    await page.route(pathPattern, (route) => route.fulfill({
      status: 503, contentType: 'application/json',
      body: JSON.stringify({ error: 'PRIVATE-BACKEND-PATH-ERROR' }),
    }));
    await detail.getByRole('button', { name: 'Attack Path' }).click();
    await pathPanel.getByText(
      'Local Attack Path API is unavailable or returned invalid references. No sample data substituted.'
    ).waitFor();
    assert.equal(await pathPanel.getByTestId('local-attack-path-edges').count(), 0);
    assert.equal(await pathPanel.getByTestId('local-attack-path-graph').count(), 0);
    await page.unroute(pathPattern);
    await pathPanel.getByRole('button', { name: 'Try again' }).click();
    await edges.locator('li').first().waitFor();
    assert.equal(await edges.locator('li').count(), 2);
    console.log('PASS: Local Attack Path missing/503 states fail closed and retry recovers');

    await detail.getByRole('button', { name: 'Overview' }).click();
    await page.route(/\/api\/v1\/incidents\/ci_browser_incident_01$/, (route) => route.fulfill({
      status: 503, contentType: 'application/json',
      body: JSON.stringify({ error: 'test-private-error' }),
    }));
    await page.reload({ waitUntil: 'networkidle' });
    await detail.getByText(
      'Local Incident API is unavailable, the record was not found, or its response is invalid. No sample data substituted.'
    ).waitFor();
    await page.unroute(/\/api\/v1\/incidents\/ci_browser_incident_01$/);
    await detail.getByRole('button', { name: 'Try again' }).click();
    await detail.getByText('Correlation Reasons (1)').waitFor();
    console.log('PASS: Local Incident detail 503 fails closed; retry restores live data');

    await page.goto(origin, { waitUntil: 'networkidle' });
    await preview.getByRole('button', { name: 'Load local results' }).click();
    await preview.getByText('Local API · 1 Incident candidates / records').waitFor();

    // HTTP 503 must be shown and never silently converted to Mock data.
    await preview.getByRole('button', { name: 'Hide local results' }).click();
    await page.route(pagesPattern, (route) => route.fulfill({
      status: 503, contentType: 'application/json',
      body: JSON.stringify({ error: 'disposable-ci-unavailable' }),
    }));
    await preview.getByRole('button', { name: 'Load local results' }).click();
    await preview.getByText(
      'Local Results API is unavailable or returned invalid data. No sample results substituted.'
    ).waitFor();
    assert.equal(await preview.getByTestId('local-detection-list').count(), 0);
    await page.unroute(pagesPattern);
    await preview.getByRole('button', { name: 'Try again' }).click();
    await preview.getByText('Local API · 2 Detection findings').waitFor();
    console.log('PASS: HTTP 503 displays error, no Mock fallback; retry recovers');

    // The list remains empty when the API returns an empty valid page.
    await preview.getByRole('button', { name: 'Hide local results' }).click();
    await page.route(pagesPattern, (route) => route.fulfill({
      status: 200, contentType: 'application/json',
      body: JSON.stringify({ items: [], total: 0, limit: 20, offset: 0 }),
    }));
    await preview.getByRole('button', { name: 'Load local results' }).click();
    await preview.getByText('No local detections.').waitFor();
    await preview.getByText('No local incidents.').waitFor();
    await page.unroute(pagesPattern);
    console.log('PASS: Empty API pages do not substitute dashboard Mock');

    const beforeHide = requests.length;
    await preview.getByRole('button', { name: 'Hide local results' }).click();
    await preview.getByText('Not connected. Click to request local Detection and Incident summaries.').waitFor();
    await page.waitForTimeout(150);
    assert.equal(requests.length, beforeHide, 'Hiding preview caused a new API request');
    await page.getByRole('heading', { name: 'Recent Incidents' }).waitFor();
    assert.deepEqual(pageErrors, [], 'Unhandled browser exceptions');
    console.log('PASS: Hide disconnects preview; existing sample Dashboard remains');
    console.log('RESULTS BROWSER E2E PASSED: synthetic PostgreSQL + FastAPI + Vite + Chromium');
  } finally {
    await browser.close();
  }
}
await run();
