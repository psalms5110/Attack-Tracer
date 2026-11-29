// Chromium smoke of the actual React dashboard via Vite -> FastAPI ->
// PostgreSQL. Runs only against services on the GitHub Actions CI runner.
// Fixture events are synthetic; this does not certify a real Lab scenario.
import assert from 'node:assert/strict';
import { chromium } from 'playwright';

const origin = 'http://127.0.0.1:5173';
const apiPattern = /\/api\/v1\/events\?/;

async function run() {
  if (process.env.GITHUB_ACTIONS !== 'true' ||
      process.env.RUN_EPHEMERAL_PG_API_TESTS !== '1') {
    throw new Error('Refusing browser integration outside disposable CI');
  }
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
    const pageErrors = [];
    const apiRequests = [];
    page.on('pageerror', (error) => pageErrors.push(error.message));
    page.on('request', (request) => {
      if (apiPattern.test(request.url())) apiRequests.push(request.url());
    });

    // The Event table and its filter now live at /events after routing
    // was split out of Dashboard (b8cffca). Keep E2E selectors in sync.
    await page.goto(`${origin}/events`, { waitUntil: 'networkidle' });
    await page.getByRole('heading', { name: 'Events' }).waitFor();
    const recent = page.locator('.glass-card').filter({
      has: page.getByRole('button', { name: 'Load local API' }),
    });
    const form = page.locator('main form');

    // The original mock UI must not make DB/API requests automatically.
    await recent.getByText('Sample Events').waitFor();
    assert.equal(apiRequests.length, 0, 'Default mock mode contacted the API');
    assert.ok(await recent.locator('tbody tr').count() > 0);
    console.log('PASS: Mock Events page remains the default and makes no API requests');

    await recent.getByRole('button', { name: 'Load local API' }).click();
    await recent.getByText('Page 1 · 25 matching Events').waitFor();
    assert.equal(await recent.locator('tbody tr').count(), 20);
    assert.match(await recent.locator('tbody').innerText(), /ci_browser_event_25/);
    assert.ok(apiRequests.length >= 1, 'Live Events API was not called');
    console.log('PASS: User opted in to real FastAPI and received 20 of 25 DB rows');

    await recent.getByRole('button', { name: 'Next' }).click();
    await recent.getByText('Page 2 · 25 matching Events').waitFor();
    assert.equal(await recent.locator('tbody tr').count(), 5);
    assert.match(await recent.locator('tbody').innerText(), /ci_browser_event_01/);
    assert.doesNotMatch(await recent.locator('tbody').innerText(), /ci_browser_event_25/);
    await recent.getByRole('button', { name: 'Previous' }).click();
    await recent.getByText('Page 1 · 25 matching Events').waitFor();
    console.log('PASS: Next/Previous preserve stable real DB pagination');

    await form.getByLabel('Source Type').selectOption('suricata');
    await form.getByRole('button', { name: 'Apply' }).click();
    await recent.getByText('Page 1 · 3 matching Events').waitFor();
    assert.equal(await recent.locator('tbody tr').count(), 3);
    assert.match(await recent.locator('tbody').innerText(), /ci_browser_event_21/);
    assert.equal(await recent.getByRole('button', { name: 'Next' }).isDisabled(), true);
    console.log('PASS: Existing EventFilter applies source_type to PostgreSQL');

    await form.getByLabel('Source Type').selectOption('nginx');
    await form.getByLabel('From (UTC)').fill('2026-10-14T12:23');
    await form.getByLabel('To (UTC)').fill('2026-10-14T12:25');
    await form.getByLabel('Source IP').fill('192.0.2.10');
    await form.getByRole('button', { name: 'Apply' }).click();
    await recent.getByText('Page 1 · 2 matching Events').waitFor();
    assert.equal(await recent.locator('tbody tr').count(), 2);
    assert.match(await recent.locator('tbody').innerText(), /ci_browser_event_23/);
    assert.match(await recent.locator('tbody').innerText(), /ci_browser_event_25/);
    console.log('PASS: Combined UTC + source + source IP filtering reaches real DB');

    await form.getByLabel('Source IP').fill('192.0.2.250');
    await form.getByRole('button', { name: 'Apply' }).click();
    await recent.getByText('No events found.').waitFor();
    await recent.getByText('Page 1 · 0 matching Events').waitFor();
    assert.equal(await recent.getByRole('button', { name: 'Next' }).isDisabled(), true);
    console.log('PASS: Empty real response does not substitute mock records');

    await form.getByRole('button', { name: 'Reset' }).click();
    await recent.getByText('Page 1 · 25 matching Events').waitFor();
    console.log('PASS: Reset returns to the first unfiltered live page');

    // Explicit HTTP failure must render an error, not switch back to Mock.
    await page.route(apiPattern, (route) => route.fulfill({
      status: 503, contentType: 'application/json',
      body: JSON.stringify({ error: 'disposable-ci-unavailable' }),
    }));
    await recent.getByRole('button', { name: 'Next' }).click();
    await recent.getByText(
      'Local Events API is unavailable or returned an invalid response. No sample data substituted.'
    ).waitFor();
    assert.equal(await recent.getByText('Local API Events (Events only)').count(), 1);
    await page.unroute(apiPattern);
    await recent.getByRole('button', { name: 'Try again' }).click();
    await recent.getByText('Page 2 · 25 matching Events').waitFor();
    console.log('PASS: API failure is explicit and retry recovers');

    const beforeSwitch = apiRequests.length;
    await recent.getByRole('button', { name: 'Use sample' }).click();
    await recent.getByText('Sample Events').waitFor();
    await page.waitForTimeout(150);
    assert.equal(apiRequests.length, beforeSwitch, 'Sample switch caused an API request');
    const evidenceUrl = /\/api\/v1\/events\/ci_browser_event_25\/evidence\/metadata$/;
    const evidenceRequests = [];
    const rawRequests = [];
    page.on('request', (request) => {
      if (evidenceUrl.test(request.url())) evidenceRequests.push(request.url());
      if (/\/api\/v1\/events\/[^/]+\/evidence$/.test(request.url())) rawRequests.push(request.url());
    });
    // The earlier retry was on page 2. Reset the query back to offset 0
    // while in sample mode before starting a new opt-in session.
    await form.getByRole('button', { name: 'Reset' }).click();
    // A Live Event link must open a real detail and request Evidence only on
    // a second, explicit click. No raw reference or record is rendered.
    await recent.getByRole('button', { name: 'Load local API' }).click();
    await recent.getByText('Page 1 · 25 matching Events').waitFor();
    await recent.getByRole('link', { name: 'ci_browser_event_25' }).click();
    const detail = page.getByTestId('local-event-detail');
    await detail.getByRole('heading', { name: 'Local Event Detail' }).waitFor();
    await detail.getByText('ci_browser_event_25').waitFor();
    assert.match(page.url(), /\/events\/ci_browser_event_25\?source=local/);
    await detail.getByTestId('controlled-event-action').waitFor();
    const displayResponse = await page.request.get(origin + '/api/v1/events/ci_browser_event_25/display');
    assert.equal(displayResponse.status(), 200);
    const eventDisplay = await displayResponse.json();
    assert.deepEqual(Object.keys(eventDisplay).sort(), [
      'event_id', 'timestamp', 'source_type', 'event_category', 'action_code', 'http_method', 'http_status',
    ].sort());
    const evidencePanel = detail.getByTestId('local-evidence-metadata');
    assert.equal(evidenceRequests.length, 0, 'Evidence fetched without clicking metadata button');

    await page.route(evidenceUrl, (route) => route.fulfill({
      status: 503, contentType: 'application/json',
      body: JSON.stringify({ detail: 'PRIVATE-SERVICE-ERROR' }),
    }));
    await evidencePanel.getByRole('button', { name: 'Load evidence metadata' }).click();
    await evidencePanel.getByText(
      'Evidence API unavailable, Event mismatch or response invalid. No sample substituted.'
    ).waitFor();
    await page.unroute(evidenceUrl);
    await evidencePanel.getByRole('button', { name: 'Try again' }).click();
    await evidencePanel.getByText('Raw reference exists').waitFor();
    await evidencePanel.getByText('Sanitized record available').waitFor();
    await evidencePanel.getByText('Server redaction applied').waitFor();
    const content = await evidencePanel.innerText();
    assert.ok(!content.includes('fabricated:25'), 'Private raw_ref locator leaked');
    // This must be guaranteed by the HTTP response itself, not only by UI
    // masking after a browser has already downloaded the protected fields.
    const safeResponse = await page.request.get(
      origin + '/api/v1/events/ci_browser_event_25/evidence/metadata',
    );
    assert.equal(safeResponse.status(), 200);
    const safeBody = await safeResponse.json();
    assert.equal(safeBody.has_raw_reference, true);
    assert.equal(safeBody.has_redacted_record, true);
    assert.equal(Object.hasOwn(safeBody, 'raw_ref'), false);
    assert.equal(Object.hasOwn(safeBody, 'redacted_raw_event'), false);
    assert.equal(rawRequests.length, 0, 'UI requested the protected full Evidence endpoint');
    assert.equal(safeResponse.headers()['cache-control'], 'no-store');
    const gated = await page.request.get(origin + '/api/v1/events/ci_browser_event_25/evidence');
    assert.equal(gated.status(), 503, 'Unconfigured full Evidence endpoint was not blocked');
    assert.ok(!content.includes('PRIVATE-'), 'Unsafe Evidence value leaked');
    assert.ok(evidenceRequests.length >= 2, 'Evidence API was not loaded on opt-in/retry');
    console.log('PASS: local Event/Evidence metadata opts in, rejects 503 and hides raw values');

    assert.deepEqual(pageErrors, [], 'Unhandled frontend browser exceptions');
    console.log('PASS: Return to Mock without more DB requests or browser errors');
    console.log('BROWSER E2E PASSED: actual Chromium + Vite + FastAPI + disposable PostgreSQL');
  } finally {
    await browser.close();
  }
}

await run();
