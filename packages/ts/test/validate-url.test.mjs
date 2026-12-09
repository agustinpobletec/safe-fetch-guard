import assert from 'node:assert/strict';
import test from 'node:test';
import {addressAllowed,validateUrl} from '../dist/esm/policy.js';

test('canonicalizes an absolute URL without retaining fragments or mutable state', () => {
  const result = validateUrl('HTTPS://PUBLIC.example.:443/a?q=1#fragment');
  assert.deepEqual(result, {
    href: 'https://public.example/a?q=1',
    scheme: 'https',
    hostname: 'public.example',
    port: 443,
    hostKind: 'dns',
  });
  assert.equal(Object.isFrozen(result), true);
  assert.throws(() => { result.hostname = 'other.example'; }, TypeError);
});

test('normalizes URL-standard numeric IPv4 forms and classifies IPv6 literals', () => {
  assert.equal(validateUrl('http://0x08080808/').hostname, '8.8.8.8');
  assert.equal(validateUrl('https://[2606:4700:4700::1111]/').hostKind, 'ipv6');
  assert.equal(validateUrl('https://[::ffff:8.8.8.8]/').hostKind, 'ipv6');
  assert.throws(() => validateUrl('http://2130706433/'), {code: 'ADDRESS'});
  assert.throws(() => validateUrl('https://[64:ff9b::a9fe:a9fe]/'), {code: 'ADDRESS'});
});

test('rejects malformed, ambiguous, credentialed and non-public destinations', () => {
  for (const input of [
    'https://user:pass@public.example/',
    'https://@public.example/',
    'https://public.example:',
    'https://public.example:65536/',
    'https://public..example/',
    'https://singlelabel/',
    'https://192.0.2.1/',
    'https://[fe80::1%25eth0]/',
    'https://public.example/\n',
  ]) {
    assert.throws(() => validateUrl(input), undefined, input);
  }
});

test('rejects empty and non-string URL inputs with the public validation error', () => {
  for (const input of ['',null,undefined]) {
    assert.throws(() => validateUrl(input),{code:'INVALID_URL'});
  }
});

test('applies scheme, port and exact host restrictions independently', () => {
  const policy = {
    allowedSchemes: ['https'],
    allowedPorts: {https: [8443]},
    allowlist: {hosts: ['api.example']},
  };
  assert.equal(validateUrl('https://api.example:8443/', policy).port, 8443);
  assert.throws(() => validateUrl('http://api.example:80/', policy), {code: 'SCHEME'});
  assert.throws(() => validateUrl('https://api.example/', policy), {code: 'PORT'});
  assert.throws(() => validateUrl('https://evil.api.example:8443/', policy), {code: 'HOST'});
});

test('host allow and deny rules are exact and survive translated-address normalization', () => {
  assert.throws(() => validateUrl('https://api.example/',{denylist:{hosts:['api.example']}}),{code:'HOST'});
  assert.throws(() => validateUrl('https://api.example/',{allowlist:{hosts:['other.example']}}),{code:'HOST'});
  assert.equal(addressAllowed('8.8.8.8',{denylist:{hosts:['8.8.8.8']}}),false);
  assert.equal(addressAllowed('::ffff:8.8.8.8',{denylist:{hosts:['8.8.8.8']}}),false);
});

test('rejects invalid policy structures before returning a URL', () => {
  for (const policy of [
    {allowedSchemes: ['ftp']},
    {allowedPorts: {https: [0]}},
    {allowlist: {hosts: ['*.example']}},
    {denylist: {cidrs: ['8.8.8.1/24']}},
    {mixedDnsAnswers: 'allow'},
    {unexpected: true},
  ]) {
    assert.throws(() => validateUrl('https://public.example/', policy), {code: 'INVALID_POLICY'});
  }
});
