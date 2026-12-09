import { SafeFetchError } from "./errors.js";

export interface Address { readonly bits: 32 | 128; readonly value: bigint }
export interface Prefix extends Address { readonly length: number }

// URL Standard IPv4 numbers. All intermediate values fit exactly in 32 bits.
function ipv4(text: string): Address | undefined {
  const parts = text.replace(/\.$/, "").split(".");
  if (parts.length > 4 || parts.includes("")) return undefined;
  let value = 0n;
  for (const [i, part] of parts.entries()) {
    let number: number;
    if (/^0x[\da-f]*$/i.test(part)) number = Number.parseInt(part.slice(2) || "0", 16);
    else if (/^0[0-7]*$/.test(part)) number = Number.parseInt(part, 8);
    else if (/^[1-9]\d*$/.test(part)) number = Number(part);
    else return undefined;
    const width = i === parts.length - 1 ? 8 * (4 - i) : 8;
    if (!Number.isInteger(number) || number >= 2 ** width) return undefined;
    value = (value << BigInt(width)) | BigInt(number);
  }
  return { bits: 32, value };
}

export function parseAddress(input: string): Address | undefined {
  if (typeof input !== "string" || !input.length || input.length > 253) return undefined;
  if (!input.includes(":")) return ipv4(input);
  let text = input;
  if (text.includes(".")) {
    const end = text.lastIndexOf(":") + 1;
    const tail = text.slice(end);
    // Embedded IPv quatreplets use strict decimal octets.
    if (!/^(?:0|[1-9]\d{0,2})(?:\.(?:0|[1-9]\d{0,2})){3}$/.test(tail)) return undefined;
    const ip = ipv4(tail);
    if (!ip) return undefined;
    text = text.slice(0, end) + (ip.value >> 16n).toString(16) + ":" + (ip.value & 65535n).toString(16);
  }
  const halves = text.split("::");
  if (halves.length > 2) return undefined;
  const left = halves[0] ? halves[0].split(":") : [];
  const right = halves[1] ? halves[1].split(":") : [];
  const omitted = 8 - left.length - right.length;
  if (halves.length === 1 ? omitted !== 0 : omitted < 1) return undefined;
  if (![...left, ...right].every(word => /^[\da-f]{1,4}$/i.test(word))) return undefined;
  let value = 0n;
  for (const word of left) value = (value << 16n) | BigInt("0x" + word);
  value <<= BigInt(omitted * 16);
  for (const word of right) value = (value << 16n) | BigInt("0x" + word);
  return { bits: 128, value };
}

export function parsePrefix(text: string): Prefix {
  const match = /^([^/]+)\/(0|[1-9]\d{0,2})$/.exec(text);
  const ip = match && parseAddress(match[1]!);
  const length = Number(match?.[2]);
  if (!ip || length > ip.bits) throw new SafeFetchError("INVALID_POLICY");
  const tailBits = BigInt(ip.bits - length);
  if ((ip.value >> tailBits) << tailBits !== ip.value) throw new SafeFetchError("INVALID_POLICY");
  return Object.freeze({ ...ip, length });
}

export function contains(prefix: Prefix, ip: Address): boolean {
  const shift = BigInt(prefix.bits - prefix.length);
  return ip.bits === prefix.bits && (prefix.value >> shift) === (ip.value >> shift);
}

function table(text: string): readonly Prefix[] {
  return Object.freeze(text.trim().split(/\s+/).map(parsePrefix));
}

// Snapshot 2026-12-08. IANA IPv4/IPv6 special-purpose registries;
// multicast (RFC 1112) and Azure's platform service address are also denied.
// https://www.iana.org/assignments/iana-ipv4-special-registry/
// https://www.iana.org/assignments/iana-ipv6-special-registry/
// https://learn.microsoft.com/en-us/azure/virtual-network/what-is-ip-address-168-63-129-16
const blocked = table(`
  0.0.0.0/8 10.0.0.0/8 100.64.0.0/10 127.0.0.0/8 169.254.0.0/16
  172.16.0.0/12 192.0.0.0/24 192.0.2.0/24 192.31.196.0/24 192.52.193.0/24
  192.88.99.0/24 192.168.0.0/16 192.175.48.0/24 198.18.0.0/15 198.51.100.0/24
  203.0.113.0/24 224.0.0.0/4 240.0.0.0/4 168.63.129.16/32
  2001::/23 2001:db8::/32 2002::/16 2620:4f:8000::/48 3fff::/20
`);
// RIR allocations from https://www.iana.org/assignments/ipv6-unicast-address-assignments/
const allocated = table(`
  2001:200::/23 2001:400::/23 2001:600::/23 2001:800::/22 2001:c00::/23
  2001:e00::/23 2001:1200::/23 2001:1400::/22 2001:1800::/23 2001:1a00::/23
  2001:1c00::/22 2001:2000::/19 2001:4000::/23 2001:4200::/23 2001:4400::/23
  2001:4600::/23 2001:4800::/23 2001:4a00::/23 2001:4c00::/23 2001:5000::/20
  2001:8000::/19 2001:a000::/20 2001:b000::/20 2003::/18 2400::/12
  2410::/12 2600::/12 2610::/23 2620::/23 2630::/12 2800::/12
  2a00::/12 2a10::/12 2c00::/12
`);

export function isPublic(ip: Address): boolean {
  return !blocked.some(range => contains(range, ip)) &&
    (ip.bits === 32 || allocated.some(range => contains(range, ip)));
}

export const mapped = parsePrefix("::ffff:0:0/96");
export const wellKnown = parsePrefix("64:ff9b::/96");
const localTranslation = parsePrefix("64:ff9b:1::/48");

export function translationPrefixes(texts: readonly string[]): readonly Prefix[] {
  const result: Prefix[] = [wellKnown];
  for (const text of texts) {
    const prefix = parsePrefix(text);
    const permittedSpace = contains(localTranslation, prefix) ||
      allocated.some(range => range.length <= prefix.length && contains(range, prefix));
    const overlaps = (p: Prefix) => contains(p, prefix) || contains(prefix, p);
    if (prefix.bits !== 128 || ![32, 40, 48, 56, 64, 96].includes(prefix.length) ||
        !permittedSpace || blocked.some(overlaps) || result.some(overlaps)) {
      throw new SafeFetchError("INVALID_POLICY");
    }
    result.push(prefix);
  }
  return result;
}

// RFC 6052 section 2.2. Non-/96 encodings skip the reserved octet at bit 64.
export function embeddedIPv4(ip: Address, prefix: Prefix): Address | undefined {
  if (prefix.length === 96) return {bits: 32, value: ip.value & 0xffffffffn};
  const highBits = BigInt(64 - prefix.length);
  const lowBits = 32n - highBits;
  const suffixBits = 56n - lowBits;
  const mask = (bits: bigint) => (1n << bits) - 1n;
  if (((ip.value >> 56n) & 255n) !== 0n || (ip.value & mask(suffixBits)) !== 0n) return undefined;
  const high = (ip.value >> 64n) & mask(highBits);
  const low = (ip.value >> suffixBits) & mask(lowBits);
  return {bits: 32, value: (high << lowBits) | low};
}
