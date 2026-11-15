import test from 'node:test';
import assert from 'node:assert/strict';
import { getSeverityBar, getSeverityRow, getSeverityStyle } from './severity.js';

const expected = {
  critical: ['rose-', 'rose-', 'rose-'],
  high: ['red-', 'red-', 'red-'],
  medium: ['amber-', 'amber-', 'border-white'],
  low: ['sky-', 'sky-', 'border-white'],
  informational: ['slate-', 'slate-', 'slate-'],
};

test('all five API contract severities have explicit styling', () => {
  for (const [severity, prefixes] of Object.entries(expected)) {
    const [stylePrefix, barPrefix, rowPrefix] = prefixes;
    assert.ok(getSeverityStyle(severity).includes(stylePrefix), severity);
    assert.ok(getSeverityBar(severity).includes(barPrefix), severity);
    assert.ok(getSeverityRow(severity).includes(rowPrefix), severity);
  }
});

test('critical is more prominent than high and never unknown', () => {
  assert.notEqual(getSeverityStyle('critical'), getSeverityStyle('high'));
  assert.notEqual(getSeverityBar('critical'), getSeverityBar('high'));
  assert.notEqual(getSeverityRow('critical'), getSeverityRow('high'));
  assert.notEqual(getSeverityStyle('critical'), getSeverityStyle(null));
});

test('case and incidental spaces do not change contract severity mapping', () => {
  for (const value of ['CRITICAL', 'Critical', ' critical ']) {
    assert.equal(getSeverityStyle(value), getSeverityStyle('critical'));
    assert.equal(getSeverityBar(value), getSeverityBar('critical'));
    assert.equal(getSeverityRow(value), getSeverityRow('critical'));
  }
});

test('unrecognized and missing values use neutral fallback', () => {
  for (const value of [null, undefined, '', 'unknown', 'constructor', 'toString', '__proto__', 42]) {
    assert.equal(getSeverityStyle(value), getSeverityStyle(null));
    assert.equal(getSeverityBar(value), getSeverityBar(null));
    assert.equal(getSeverityRow(value), getSeverityRow(null));
  }
});
