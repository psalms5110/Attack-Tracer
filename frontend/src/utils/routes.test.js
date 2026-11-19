import test from 'node:test';
import assert from 'node:assert/strict';
import { detectionPath, eventPath } from './routes.js';
import { detectionsForEvent, findById } from './lookup.js';

test('detail paths encode opaque IDs without interpreting them', () => {
  assert.equal(eventPath('evt_base001_nginx_001'), '/events/evt_base001_nginx_001');
  assert.equal(detectionPath('det_synthetic_001'), '/detections/det_synthetic_001');
  assert.equal(eventPath('evt/../admin?x=1'), '/events/evt%2F..%2Fadmin%3Fx%3D1');
});

test('missing or invalid IDs never produce a link', () => {
  for (const value of [null, undefined, '', '   ', 42, {}]) {
    assert.equal(eventPath(value), null);
    assert.equal(detectionPath(value), null);
  }
});

test('findById matches the exact ID only', () => {
  const items = [{ event_id: 'evt_1' }, { event_id: 'evt_10' }];
  assert.equal(findById(items, 'event_id', 'evt_1'), items[0]);
  assert.equal(findById(items, 'event_id', 'evt_'), null);
  assert.equal(findById(items, 'event_id', 'missing'), null);
  assert.equal(findById(null, 'event_id', 'evt_1'), null);
  assert.equal(findById(items, 'event_id', ''), null);
});

test('detectionsForEvent follows event_ids references only', () => {
  const detections = [
    { detection_id: 'det_1', event_ids: ['evt_1', 'evt_2'] },
    { detection_id: 'det_2', event_ids: ['evt_3'] },
    { detection_id: 'det_3', event_ids: null },
    null,
  ];
  assert.deepEqual(
    detectionsForEvent(detections, 'evt_1').map((d) => d.detection_id),
    ['det_1'],
  );
  assert.deepEqual(detectionsForEvent(detections, 'evt_none'), []);
  assert.deepEqual(detectionsForEvent(null, 'evt_1'), []);
});
