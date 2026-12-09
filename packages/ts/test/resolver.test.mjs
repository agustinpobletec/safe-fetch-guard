import assert from 'node:assert/strict';
import test from 'node:test';
import {resolvePeers} from '../dist/esm/resolver.js';
import {validateUrl} from '../dist/esm/policy.js';

function target(input = 'https://fixture.example/') {
  return validateUrl(input);
}

test('resolves DNS names once with all addresses and an absolute name', async () => {
  const calls = [];
  const peers = await resolvePeers(target(), {}, async name => {
    calls.push(name);
    return [
      {address: '8.8.8.8', family: 4},
      {address: '2001:4860:4860::8888', family: 6},
      {address: '8.8.8.8', family: 4},
    ];
  });
  assert.deepEqual(calls, ['fixture.example.']);
  assert.deepEqual(peers, ['8.8.8.8', '2001:4860:4860::8888']);
});

test('does not resolve literal IPv4 or IPv6 destinations', async () => {
  for (const input of ['https://8.8.8.8/', 'https://[2606:4700:4700::1111]/']) {
    const url = target(input);
    const peers = await resolvePeers(url, {}, async () => {
      assert.fail('literal address must not be resolved');
    });
    assert.deepEqual(peers, [url.hostname]);
  }
});

test('rejects mixed DNS answers by default and filters only approved peers on request', async () => {
  const answers = [
    {address: '8.8.8.8', family: 4},
    {address: '127.0.0.1', family: 4},
    {address: '1.1.1.1', family: 4},
  ];
  const lookup = async () => answers;
  await assert.rejects(resolvePeers(target(), {}, lookup), {code: 'ADDRESS'});
  assert.deepEqual(await resolvePeers(target(), {mixedDnsAnswers: 'filter'}, lookup),
    ['8.8.8.8', '1.1.1.1']);
  await assert.rejects(resolvePeers(target(), {mixedDnsAnswers: 'filter'},
    async () => [answers[1]]), {code: 'ADDRESS'});
});

test('maps resolver failures, empty results, and malformed answers to DNS errors', async () => {
  await assert.rejects(resolvePeers(target(), {}, async () => { throw new Error('private data'); }),
    error => error.code === 'DNS' && !error.message.includes('private data'));
  await assert.rejects(resolvePeers(target(), {}, async () => []), {code: 'DNS'});
  for (const answers of [
    [null],
    [{address: '127.0.0.1', family: 6}],
    [{address: 'fe80::1%eth0', family: 6}],
    [{address: 'not-an-address', family: 4}],
  ]) {
    await assert.rejects(resolvePeers(target(), {}, async () => answers), {code: 'DNS'});
  }
});
