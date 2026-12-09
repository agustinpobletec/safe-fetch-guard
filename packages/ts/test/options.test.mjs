import assert from 'node:assert/strict';
import test from 'node:test';
import {snapshotOptions} from '../dist/esm/options.js';

test('snapshots documented defaults and policy data before asynchronous work', () => {
  const policy = {allowedSchemes: ['https']};
  const snapshot = snapshotOptions({policy});
  policy.allowedSchemes.push('http');
  assert.deepEqual({
    method: snapshot.method,
    maxRedirects: snapshot.maxRedirects,
    timeoutMs: snapshot.timeoutMs,
    maxResponseBytes: snapshot.maxResponseBytes,
    policy: snapshot.policy,
  }, {
    method: 'GET',
    maxRedirects: 3,
    timeoutMs: 5000,
    maxResponseBytes: 1048576,
    policy: {allowedSchemes: ['https']},
  });
  assert.equal(snapshotOptions({method: 'HEAD', maxRedirects: 0}).maxRedirects, 0);
});

test('rejects every present headers property, even when its value is undefined', () => {
  for (const headers of [undefined, {}, {Host: 'secret'}, null, 'secret']) {
    assert.throws(() => snapshotOptions({headers}), error =>
      error.code === 'INVALID_POLICY' && /headers/i.test(error.message) &&
      !error.message.includes('secret'));
  }
});

test('rejects undocumented request controls and accessor properties', () => {
  for (const options of [
    {agent: {}}, {dispatcher: {}}, {proxy: true}, {rejectUnauthorized: false},
    {ca: 'private'}, {body: ''}, {method: 'POST'}, {extra: true},
    Object.defineProperty({}, 'method', {get() { throw new Error('must not run'); }}),
    {[Symbol('option')]: true},
  ]) {
    assert.throws(() => snapshotOptions(options), {code: 'INVALID_POLICY'});
  }
});

test('enforces redirect, deadline, and decoded-size option bounds', () => {
  assert.equal(snapshotOptions({
    maxRedirects: 3,
    timeoutMs: 120000,
    maxResponseBytes: 67108864,
  }).timeoutMs, 120000);
  for (const options of [
    {maxRedirects: -1}, {maxRedirects: 4}, {maxRedirects: 1.5},
    {timeoutMs: 0}, {timeoutMs: 120001}, {timeoutMs: Number.NaN},
    {maxResponseBytes: 0}, {maxResponseBytes: 67108865},
    {maxResponseBytes: 1.25},
  ]) {
    assert.throws(() => snapshotOptions(options), {code: 'INVALID_POLICY'});
  }
});

test('accepts only native AbortSignal values', () => {
  assert.equal(snapshotOptions({signal: new AbortController().signal}).signal instanceof AbortSignal, true);
  assert.throws(() => snapshotOptions({signal: {aborted: false}}), {code: 'INVALID_POLICY'});
});

test('accepts null-prototype options and rejects inherited or unclonable data', () => {
  assert.equal(snapshotOptions(Object.create(null)).method, 'GET');
  assert.throws(() => snapshotOptions(Object.create({method: 'GET'})), {code: 'INVALID_POLICY'});
  assert.throws(() => snapshotOptions({policy: {allowedSchemes: () => ['https']}}), {code: 'INVALID_POLICY'});
});
