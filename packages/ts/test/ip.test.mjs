import assert from 'node:assert/strict';
import test from 'node:test';
import {
  contains, embeddedIPv4, isPublic, parseAddress, parsePrefix,
} from '../dist/esm/ip.js';

const ipv4 = value => ({bits: 32, value: BigInt(value)});

test('parses URL-standard IPv4 number forms to identical bytes', () => {
  for (const address of ['8.8.8.8', '010.010.010.010', '0x08080808',
    '134744072', '8.8.2056', '8.0x8.010.8']) {
    assert.deepEqual(parseAddress(address), ipv4('0x08080808'), address);
  }
  for (const address of ['256.1.1.1', '8.8.8.8.8', '08.8.8.8', '0x100000000']) {
    assert.equal(parseAddress(address), undefined, address);
  }
});

test('parses IPv6 compression and embedded IPv4 and rejects ambiguous scopes', () => {
  assert.deepEqual(parseAddress('2001:4860:4860::8888'), {
    bits: 128,
    value: BigInt('0x20014860486000000000000000008888'),
  });
  assert.deepEqual(parseAddress('::ffff:8.8.8.8'), {
    bits: 128,
    value: (0xffffn << 32n) | 0x08080808n,
  });
  for (const address of ['fe80::1%eth0', '1::2::3', '1:2:3:4:5:6:7']) {
    assert.equal(parseAddress(address), undefined, address);
  }
});

test('matches CIDRs on binary prefix boundaries', () => {
  const prefix = parsePrefix('8.8.8.0/24');
  assert.equal(contains(prefix, parseAddress('8.8.8.255')), true);
  assert.equal(contains(prefix, parseAddress('8.8.9.0')), false);
  assert.throws(() => parsePrefix('8.8.8.1/24'), {code: 'INVALID_POLICY'});
  assert.throws(() => parsePrefix('2001:4860::/129'), {code: 'INVALID_POLICY'});
});

test('denies special-use ranges while allowing allocated global IPv6', () => {
  for (const address of ['100.64.0.1', '192.0.0.9', '168.63.129.16',
    '2001:db8::1', 'fe80::1']) {
    assert.equal(isPublic(parseAddress(address)), false, address);
  }
  assert.equal(isPublic(parseAddress('2001:4860:4860::8888')), true);
});

test('extracts RFC 6052 IPv4 values for every standardized prefix length', () => {
  // RFC 6052 section 2.2 encodings of 192.0.2.33.
  const vectors = [
    ['2001:db8:c000:221::', '2001:db8::/32'],
    ['2001:db8:1c0:2:21::', '2001:db8:100::/40'],
    ['2001:db8:122:c000:2:2100::', '2001:db8:122::/48'],
    ['2001:db8:122:3c0:0:221::', '2001:db8:122:300::/56'],
    ['2001:db8:122:344:c0:2:2100:0', '2001:db8:122:344::/64'],
    ['2001:db8:122:344::c000:221', '2001:db8:122:344::/96'],
  ];
  for (const [address, prefix] of vectors) {
    assert.deepEqual(embeddedIPv4(parseAddress(address), parsePrefix(prefix)), ipv4('0xc0000221'), prefix);
  }
  assert.equal(embeddedIPv4(
    parseAddress('2001:db8:122:344:c0:2:2100:1'),
    parsePrefix('2001:db8:122:344::/64'),
  ), undefined);
});
