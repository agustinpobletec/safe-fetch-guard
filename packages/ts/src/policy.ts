import { URL } from "node:url";
import { SafeFetchError } from "./errors.js";
import {
  contains, embeddedIPv4, isPublic, mapped, parseAddress, parsePrefix, translationPrefixes,
  type Address, type Prefix,
} from "./ip.js";

export type Scheme = "http" | "https";
export interface Rules { hosts?: readonly string[]; cidrs?: readonly string[] }
export interface UrlPolicy {
  allowedSchemes?: readonly Scheme[];
  allowedPorts?: Partial<Record<Scheme, readonly number[]>>;
  allowlist?: Rules;
  denylist?: Rules;
  mixedDnsAnswers?: "reject" | "filter";
  nat64Prefixes?: readonly string[];
}
export interface ValidatedUrl {
  readonly href: string;
  readonly scheme: Scheme;
  readonly hostname: string;
  readonly port: number;
  readonly hostKind: "dns" | "ipv4" | "ipv6";
}

function invalid(): never { throw new SafeFetchError("INVALID_POLICY"); }

function keys(value: unknown, permitted: readonly string[]): void {
  if (value === null || typeof value !== "object" ||
      ![null, Object.prototype].includes(Object.getPrototypeOf(value))) invalid();
  for (const key of Reflect.ownKeys(value)) {
    if (typeof key !== "string" || !permitted.includes(key) ||
        !("value" in Object.getOwnPropertyDescriptor(value, key)!)) invalid();
  }
}

function list<T>(value: readonly T[], valid: (item: T) => boolean): readonly T[] {
  if (!Array.isArray(value)) invalid();
  for (const item of value) if (!valid(item)) invalid();
  return value;
}

function dnsName(host: string): boolean {
  return host.length <= 253 && host.includes(".") &&
    host.split(".").every(label => /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(label));
}

function canonicalRule(host: string): string {
  const ip = parseAddress(host);
  if (ip) return ip.bits + "/" + ip.value.toString(16);
  if (!dnsName(host) || /^(?:\d+|0x[\da-f]*)$/i.test(host.split(".").at(-1)!)) invalid();
  return host;
}

function rules(value: Rules | undefined) {
  if (value === undefined) return {};
  keys(value, ["hosts", "cidrs"]);
  const strings = (items: readonly string[]) => list(items, item => typeof item === "string");
  return {
    hosts: value.hosts === undefined ? undefined : strings(value.hosts).map(canonicalRule),
    cidrs: value.cidrs === undefined ? undefined : strings(value.cidrs).map(parsePrefix),
  };
}

function compile(policy: UrlPolicy) {
  keys(policy, ["allowedSchemes", "allowedPorts", "allowlist", "denylist", "mixedDnsAnswers", "nat64Prefixes"]);
  if (policy.allowedSchemes !== undefined) list(policy.allowedSchemes, s => s === "http" || s === "https");
  if (policy.allowedPorts !== undefined) {
    keys(policy.allowedPorts, ["http", "https"]);
    for (const ports of Object.values(policy.allowedPorts)) {
      list(ports, n => Number.isSafeInteger(n) && n >= 1 && n <= 65535);
    }
  }
  if (policy.mixedDnsAnswers !== undefined && !["reject", "filter"].includes(policy.mixedDnsAnswers)) invalid();
  const prefixes = policy.nat64Prefixes === undefined ? [] : list(policy.nat64Prefixes, p => typeof p === "string");
  return { allow: rules(policy.allowlist), deny: rules(policy.denylist), nat64: translationPrefixes(prefixes) };
}

function record(value: unknown, permitted: readonly string[]): Record<string, unknown> {
  keys(value, permitted);
  const copy: Record<string, unknown> = {};
  for (const key of Reflect.ownKeys(value as object) as string[]) {
    copy[key] = Object.getOwnPropertyDescriptor(value, key)!.value;
  }
  return copy;
}

function items(value: unknown): unknown {
  if (!Array.isArray(value)) return value;
  const copy: unknown[] = [];
  for (let index = 0; index < value.length; index++) {
    if (!(index in value)) invalid();
    copy.push(value[index]);
  }
  return copy;
}

// A validated plain copy that keeps every own member, enumerable or not.
// Both public entry points evaluate this copy, so neither can see rules the other drops.
export function snapshotPolicy(policy: unknown): UrlPolicy {
  try {
    const copy = record(policy,
      ["allowedSchemes", "allowedPorts", "allowlist", "denylist", "mixedDnsAnswers", "nat64Prefixes"]);
    for (const name of ["allowedSchemes", "nat64Prefixes"]) {
      if (copy[name] !== undefined) copy[name] = items(copy[name]);
    }
    for (const [name, members] of [
      ["allowedPorts", ["http", "https"]], ["allowlist", ["hosts", "cidrs"]], ["denylist", ["hosts", "cidrs"]],
    ] as const) {
      if (copy[name] === undefined) continue;
      const nested = record(copy[name], members);
      for (const key of Object.keys(nested)) nested[key] = items(nested[key]);
      copy[name] = nested;
    }
    compile(copy as UrlPolicy);
    return copy as UrlPolicy;
  } catch {
    invalid();
  }
}

function approved(ip: Address, config: ReturnType<typeof compile>): boolean {
  const translation = contains(mapped, ip) ? mapped : config.nat64.find(p => contains(p, ip));
  const effective = translation ? embeddedIPv4(ip, translation) : ip;
  if (!effective || !isPublic(effective)) return false;
  const matches = (p: Prefix) => contains(p, ip) || contains(p, effective);
  const deniedHost = (a: Address) => config.deny.hosts?.includes(a.bits + "/" + a.value.toString(16));
  return !deniedHost(ip) && !deniedHost(effective) && !config.deny.cidrs?.some(matches) &&
    (config.allow.cidrs === undefined || config.allow.cidrs.some(matches));
}

export function addressAllowed(address: string, policy: UrlPolicy): boolean {
  const ip = parseAddress(address);
  if (!ip) throw new SafeFetchError("ADDRESS");
  return approved(ip, compile(policy));
}

function cleanReference(raw: string): void {
  if (typeof raw !== "string" || !raw || /[\s\\\u0000-\u001f\u007f\u0085\ud800-\udfff]/u.test(raw)) {
    throw new SafeFetchError("INVALID_URL");
  }
}

function authority(reference: string): string {
  const raw = reference.split(/[/?#]/, 1)[0]!;
  if (raw.includes("@")) throw new SafeFetchError("CREDENTIALS");
  if (!raw || raw.includes("%") || /[^\x21-\x7e]/.test(raw)) throw new SafeFetchError("HOST");
  const host = /^(\[[\da-f:.]+\]|[^:[\]]+)(?::[0-9]+)?$/i.exec(raw)?.[1];
  if (!host) throw new SafeFetchError("HOST");
  const name = host.startsWith("[") ? host.slice(1, -1) : host.replace(/\.$/, "");
  if (name.endsWith(".")) throw new SafeFetchError("HOST");
  return name.toLowerCase();
}

function absolute(raw: string) {
  cleanReference(raw);
  const match = /^([a-z][a-z\d+.-]*):\/\//i.exec(raw);
  if (!match) throw new SafeFetchError("INVALID_URL");
  const scheme = match[1]!.toLowerCase();
  if (scheme !== "https" && scheme !== "http") throw new SafeFetchError("SCHEME");
  const rawHost = authority(raw.slice(match[0].length));
  let url: URL;
  try { url = new URL(raw); } catch { throw new SafeFetchError("INVALID_URL"); }
  const host = url.hostname.replace(/^\[|\]$/g, "").replace(/\.$/, "");
  const ip = parseAddress(host);
  const original = parseAddress(rawHost);
  if (ip || original) {
    if (!ip || !original || ip.bits !== original.bits || ip.value !== original.value) throw new SafeFetchError("HOST");
  } else {
    if (rawHost !== host || !dnsName(host) || host.endsWith(".localhost")) throw new SafeFetchError("HOST");
    url.hostname = host;
  }
  url.hash = "";
  return {url, host, ip, scheme: scheme as Scheme};
}

export function validateUrl(input: string, options: UrlPolicy = {}): ValidatedUrl {
  const policy = snapshotPolicy(options);
  const config = compile(policy);
  const {url, host, ip, scheme} = absolute(input);
  if (policy.allowedSchemes && !policy.allowedSchemes.includes(scheme)) throw new SafeFetchError("SCHEME");
  const defaultPort = scheme === "https" ? 443 : 80;
  const port = url.port ? Number(url.port) : defaultPort;
  if (!(policy.allowedPorts?.[scheme] ?? [defaultPort]).includes(port)) throw new SafeFetchError("PORT");
  const hostKey = ip ? ip.bits + "/" + ip.value.toString(16) : host;
  if (config.deny.hosts?.includes(hostKey) || (config.allow.hosts && !config.allow.hosts.includes(hostKey))) {
    throw new SafeFetchError("HOST");
  }
  if (ip && !approved(ip, config)) throw new SafeFetchError("ADDRESS");
  return Object.freeze({href: url.href, hostname: host, scheme, port, hostKind: ip ? (ip.bits === 32 ? "ipv4" : "ipv6") : "dns"});
}

export function resolveRedirect(location: string, base: string): string {
  cleanReference(location);
  if (/^[a-z][a-z\d+.-]*:/i.test(location)) return absolute(location).url.href;
  if (location.startsWith("//")) return absolute(new URL(base).protocol + location).url.href;
  try { return new URL(location, base).href; } catch { throw new SafeFetchError("REDIRECT"); }
}
