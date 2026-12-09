import assert from 'node:assert/strict';
import test from 'node:test';

const policy = () => import('../dist/esm/policy.js');

test('raw URL syntax, origin and scheme restrictions', async () => {
  const {validateUrl, resolveRedirect} = await policy();
  for (const raw of ['https://@public.example', 'https://public.example:', 'https://[fe80::1%25eth0]', 'https:////public.example', 'ftp://public.example', 'https://public.example:80', 'https://localhost.', 'https://é.example']) {
    assert.throws(() => validateUrl(raw));
  }
  const result = validateUrl('HTTPS://PUBLIC.example.:443/p?q=1#f');
  assert.equal(result.href, 'https://public.example/p?q=1');
  assert.ok(Object.isFrozen(result));
  assert.throws(() => resolveRedirect('//@public.example/x', result.href));
  assert.equal(resolveRedirect('../b',result.href),'https://public.example/b');
});

test('numeric spellings and exact CIDR precedence', async () => {
  const {validateUrl,addressAllowed} = await policy();
  for(const host of ['8.8.8.8','010.0x08.2056','134744072','0x08080808']) {
    assert.equal(validateUrl('https://'+host).hostname,'8.8.8.8');
  }
  assert.equal(addressAllowed('::ffff:8.8.8.8',{denylist:{cidrs:['8.8.8.0/24']}}),false);
  assert.equal(addressAllowed('64:ff9b::808:808',{allowlist:{cidrs:['8.8.8.8/32']}}),true);
  assert.equal(addressAllowed('8.8.8.9',{allowlist:{cidrs:['8.8.8.8/32']}}),false);
  assert.throws(() => validateUrl('https://public.example',{denylist:{cidrs:['8.8.8.8/24']}}),{code:'INVALID_POLICY'});
});

test('network-specific translation layout enforces reserved octet and suffix', async () => {
  const {addressAllowed} = await policy();
  const p = {nat64Prefixes:['64:ff9b:1:1234::/64']};
  assert.equal(addressAllowed('64:ff9b:1:1234:8:808:800:0',p),true);
  assert.equal(addressAllowed('64:ff9b:1:1234:8:808:800:1',p),false);
  assert.equal(addressAllowed('64:ff9b:1:1234:108:808:800:0',p),false);
  assert.equal(addressAllowed('64:ff9b:1:1234::',{}),false);
  assert.throws(() => addressAllowed('::garbage',{}),{code:'ADDRESS'});
});

test('relative redirect resolution rejects an invalid base URL', async () => {
  const {resolveRedirect} = await policy();
  assert.throws(() => resolveRedirect('/next','not a URL'),{code:'REDIRECT'});
});

test('invalid policy shapes and URL parser failures use typed errors', async () => {
  const {validateUrl} = await policy();
  for (const invalidPolicy of [null, [], new Date(), {allowedSchemes: ['ftp']}]) {
    assert.throws(
      () => validateUrl('https://public.example/', invalidPolicy),
      {code: 'INVALID_POLICY'},
    );
  }
  assert.throws(
    () => validateUrl('https://public.example/', {allowedSchemes: []}),
    {code: 'SCHEME'},
  );
  assert.throws(
    () => validateUrl('https://public.example/', {allowedPorts: {https: []}}),
    {code: 'PORT'},
  );
  assert.throws(
    () => validateUrl('https://public.example:99999/'),
    {code: 'INVALID_URL'},
  );
});
