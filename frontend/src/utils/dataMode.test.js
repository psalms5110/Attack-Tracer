import test from 'node:test';
import assert from 'node:assert/strict';
import { LOCAL, SAMPLE, modeFromSearch, modeSwitchTarget, withMode } from './dataMode.js';
import { detectionLink, eventLink, incidentLink, listLink } from './routes.js';

test('only ?source=local selects the local mode', () => {
  assert.equal(modeFromSearch('?source=local'), LOCAL);
  assert.equal(modeFromSearch('?source=local&tab=path'), LOCAL);
  for (const value of ['', '?source=LOCAL', '?source=api', '?tab=path', undefined]) {
    assert.equal(modeFromSearch(value), SAMPLE, String(value));
  }
});

test('withMode adds or removes source and keeps other params', () => {
  assert.equal(withMode('/events', LOCAL), '/events?source=local');
  assert.equal(withMode('/events?source=local', SAMPLE), '/events');
  assert.equal(withMode('/incidents/a?tab=path', LOCAL), '/incidents/a?tab=path&source=local');
  assert.equal(withMode('/events', LOCAL, { source_type: 'nginx' }), '/events?source_type=nginx&source=local');
  assert.equal(withMode('/events?source_type=nginx', SAMPLE, { source_type: null }), '/events');
  assert.equal(withMode(null, LOCAL), null);
});

test('mode-aware detail links keep the page mode and encode IDs', () => {
  assert.equal(eventLink('evt/1', LOCAL), '/events/evt%2F1?source=local');
  assert.equal(detectionLink('det_1', SAMPLE), '/detections/det_1');
  assert.equal(incidentLink('inc_1', LOCAL, 'path'), '/incidents/inc_1?tab=path&source=local');
  assert.equal(incidentLink('inc_1', LOCAL, 'overview'), '/incidents/inc_1?source=local');
  assert.equal(incidentLink('', LOCAL), null);
  assert.equal(listLink('/detections', LOCAL), '/detections?source=local');
});

test('switching mode from a detail page goes to its list', () => {
  assert.equal(modeSwitchTarget('/incidents/inc_1', LOCAL), '/incidents?source=local');
  assert.equal(modeSwitchTarget('/events/evt_1', SAMPLE), '/events');
  assert.equal(modeSwitchTarget('/', LOCAL), '/?source=local');
  assert.equal(modeSwitchTarget('/unknown/path', LOCAL), '/?source=local');
});
