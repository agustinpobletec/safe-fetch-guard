import assert from "node:assert/strict";
import { isIP } from "node:net";
import test from "node:test";
import { SafeFetchError } from "../dist/esm/errors.js";
import { parseAddress } from "../dist/esm/ip.js";
import { addressAllowed } from "../dist/esm/policy.js";

const SEED = 0x5eedc0de;

function generator(seed) {
  let state = seed >>> 0;
  return () => {
    state ^= state << 13;
    state ^= state >>> 17;
    state ^= state << 5;
    return state >>> 0;
  };
}

function ipv4Text(value) {
  return [24n,16n,8n,0n].map(shift => Number((value >> shift) & 255n)).join(".");
}

function ipv6Text(value, compress = true) {
  const words = Array.from({length:8},(_,index) =>
    Number((value >> BigInt((7-index)*16)) & 0xffffn));
  if (!compress) return words.map(word => word.toString(16)).join(":");
  let bestStart = -1;
  let bestLength = 1;
  for (let index = 0; index < words.length;) {
    if (words[index] !== 0) { index++; continue; }
    let end = index + 1;
    while (end < words.length && words[end] === 0) end++;
    if (end-index > bestLength) {
      bestStart = index;
      bestLength = end-index;
    }
    index = end;
  }
  if (bestStart < 0) return words.map(word => word.toString(16)).join(":");
  const left = words.slice(0,bestStart).map(word => word.toString(16)).join(":");
  const right = words.slice(bestStart+bestLength).map(word => word.toString(16)).join(":");
  return `${left}::${right}`;
}

function classification(text) {
  try {
    addressAllowed(text,{});
    return "allowed";
  } catch (error) {
    if (!(error instanceof SafeFetchError)) throw error;
    return error.code;
  }
}

function randomIPv6(next) {
  return (BigInt(next()) << 96n) | (BigInt(next()) << 64n) |
    (BigInt(next()) << 32n) | BigInt(next());
}

test(`deterministic IP parser properties (seed 0x${SEED.toString(16)})`, () => {
  const next = generator(SEED);
  const invalidInputs = [undefined,null,0,Symbol("address"),{},...Array.from({length:256},() => {
    const alphabet = "0123456789abcdefABCDEF.:/%[]@#\\\\ \t";
    const length = next() % 80;
    return Array.from({length},() => alphabet[next() % alphabet.length]).join("");
  })];
  for (const input of invalidInputs) {
    assert.doesNotThrow(() => {
      try {
        parseAddress(input);
      } catch (error) {
        if (!(error instanceof SafeFetchError)) throw error;
      }
    });
  }
  for (const input of [
    "192.0.2.256",
    "1.2.3.4.5",
    "0xzz",
    "1::2::3",
    "1:2:3:4:5:6:7:8:9",
    "fe80::1%1",
  ]) {
    assert.equal(parseAddress(input), undefined, `malformed address accepted: ${input}`);
  }

  for (let index = 0; index < 256; index++) {
    const value = BigInt(next());
    const canonical = ipv4Text(value);
    const spellings = [
      canonical,
      value.toString(),
      `0x${value.toString(16)}`,
      [24n,16n,8n,0n].map(shift => `0x${Number((value >> shift) & 255n).toString(16)}`).join("."),
      `${Number((value >> 24n) & 255n)}.${Number((value >> 16n) & 255n)}.${Number(value & 0xffffn)}`,
      `${Number((value >> 24n) & 255n)}.${Number(value & 0xffffffn)}`,
    ];
    const parsed = parseAddress(canonical);
    assert.deepEqual(parsed,{bits:32,value});
    assert.equal(isIP(canonical),4);
    assert.deepEqual(parseAddress(ipv4Text(parsed.value)),parsed);
    const expected = classification(canonical);
    for (const spelling of spellings) {
      assert.deepEqual(parseAddress(spelling),parsed);
      assert.equal(classification(spelling),expected);
    }

    const mapped = `::ffff:${canonical}`;
    const nat64 = `64:ff9b::${(value >> 16n).toString(16)}:${(value & 0xffffn).toString(16)}`;
    assert.equal(classification(mapped),expected);
    assert.equal(classification(nat64),expected);
  }

  for (let index = 0; index < 256; index++) {
    const value = randomIPv6(next);
    const canonical = ipv6Text(value);
    const parsed = parseAddress(canonical);
    assert.deepEqual(parsed,{bits:128,value});
    assert.equal(isIP(canonical),6);
    assert.deepEqual(parseAddress(ipv6Text(value,false)),parsed);
    assert.equal(classification(ipv6Text(value,false)),classification(canonical));
  }
});
