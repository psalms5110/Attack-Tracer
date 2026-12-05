import test from 'node:test';
import assert from 'node:assert/strict';
import { readDetectionDisplay, readIncidentDisplay } from './resultDisplay.js';
import { fetchDetectionDisplay } from './resultsApi.js';
const recon = { detection_id: 'd1', basis_code: 'recon', unique_dst_port_count: 4, observed_span_seconds: 2, time_window_seconds: 10 };
test('controlled display rejects arbitrary codes, extra text and invalid metrics', () => {
  assert.deepEqual(readDetectionDisplay(recon, 'd1'), recon);
  for (const value of [{ ...recon, basis_code: 'arbitrary' }, { ...recon, reason: 'private' },
    { ...recon, observed_span_seconds: 11 }, { ...recon, unique_dst_port_count: true },
    { ...recon, basis_code: 'host' }, { ...recon, detection_id: 'd2' }]) {
    assert.throws(() => readDetectionDisplay(value, 'd1'));
  }
});
test('incident display binds codes to exactly the selected reasons', () => {
  const valid = { incident_id: 'i1', title_code: null, reasons: [{ reason_id: 'r1', reason_code: 'web_host' }, { reason_id: 'r2', reason_code: null }] };
  assert.deepEqual(readIncidentDisplay(valid, 'i1', ['r2', 'r1']), valid);
  for (const value of [{ ...valid, title_code: 'private' }, { ...valid, incident_id: 'i2' },
    { ...valid, reasons: [valid.reasons[0], valid.reasons[0]] },
    { ...valid, reasons: [{ ...valid.reasons[0], description: 'private' }, valid.reasons[1]] }]) {
    assert.throws(() => readIncidentDisplay(value, 'i1', ['r1', 'r2']));
  }
});
test('display adapter requests read-only endpoint and rejects unknown codes', async () => {
  const fake = async (url, options) => {
    assert.equal(url, '/api/v1/detections/d1/display');
    assert.equal(options.method, 'GET');
    return { ok: true, headers: { get: () => 'application/json' }, json: async () => recon };
  };
  assert.deepEqual(await fetchDetectionDisplay({ detectionId: 'd1', fetchImpl: fake }), recon);
  await assert.rejects(fetchDetectionDisplay({ detectionId: 'd1', fetchImpl: async () => ({
    ok: true, headers: { get: () => 'application/json' }, json: async () => ({ ...recon, basis_code: 'private' }),
  }) }));
});
