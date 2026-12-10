# @agustinpobletec/safe-fetch-guard

A defensive Node.js library for applications that fetch URLs supplied by users. It provides pure URL validation and guarded HTTP fetching with destination checks, approved-IP connection pinning, per-hop redirect validation, and response bounds. The package is not yet published.

## Install

After publication:

```sh
npm install @agustinpobletec/safe-fetch-guard
```

Requires Node.js 22, 24, or 26, as declared in this package's [`engines`](package.json) and exercised by the [CI matrix](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/.github/workflows/ci.yml). Version 0.x may change before 1.0.

## Quick example

This short example is illustrative and not run by CI because it would make an outbound request. Framework examples are in the [integration guide](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/docs/INTEGRATIONS.md).

```js executable
import { SafeFetchError, safeFetch, validateUrl } from "@agustinpobletec/safe-fetch-guard";
const input = "https://example.com/";
try {
  validateUrl(input);
  const response = await safeFetch(input);
  console.log(response.status);
} catch (error) {
  if (error instanceof SafeFetchError) console.error(error.code);
  else throw error;
}
```

`validateUrl` is synchronous and performs no DNS or network I/O; it checks URL syntax, policy and IP literals. `safeFetch` repeats validation and performs guarded DNS and transport work for each hop.

## Options and defaults

| Option | Default | Description |
| --- | ---: | --- |
| `method` | `GET` | `GET` or `HEAD` only. Request bodies are unsupported. |
| `maxRedirects` | 3 | Integer from 0 to 3; counts followed redirects. |
| `timeoutMs` | 5,000 | Total deadline in milliseconds, including DNS and response reading; range 1–120,000. |
| `maxResponseBytes` | 1,048,576 | Maximum decoded response bytes (1 MiB); range 1–67,108,864. |
| `signal` | none | Optional `AbortSignal`. |
| `headers` | unsupported | Any own `headers` key, including one set to `undefined`, causes `INVALID_POLICY`. |
| `policy` | default URL policy | Pass a `UrlPolicy` object here. |

### URL policy

Pass these keys inside `safeFetch(url, { policy: { … } })` or directly as the second argument to `validateUrl`.

| Option | Default | Description |
| --- | ---: | --- |
| `allowedSchemes` | `http`, `https` | Explicit schemes replace the default set. |
| `allowedPorts` | HTTP 80; HTTPS 443 | Per-scheme lists replace that scheme's default ports. |
| `allowlist` | none | Optional exact canonical host and CIDR restrictions. |
| `denylist` | none | Optional exact host and CIDR denials; built-in address denials always apply. |
| `mixedDnsAnswers` | `reject` | `filter` is an explicit opt-in to discard denied DNS answers. |
| `nat64Prefixes` | none | Optional operator-configured RFC 6052 translation prefixes. |

The defaults are implemented in [`src/options.ts`](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/packages/ts/src/options.ts) and [`src/policy.ts`](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/packages/ts/src/policy.ts). Tests are linked in the [TypeScript source repository](https://github.com/agustinpobletec/safe-fetch-guard/tree/main/packages/ts/test).

## Errors

`SafeFetchError` exposes a stable `code`. Messages are fixed and omit raw URLs, DNS answers, IP addresses, causes, headers, paths and query strings.

| Code | When it occurs |
| --- | --- |
| `INVALID_POLICY` | An unsupported option or malformed policy is supplied. |
| `INVALID_URL` | URL syntax is invalid or incomplete. |
| `CREDENTIALS` | The URL contains user information. |
| `SCHEME` | The scheme is unsupported or disallowed by policy. |
| `PORT` | The effective port is not allowed. |
| `HOST` | The host is malformed, denied by host rules, or not permitted by an allowlist. |
| `ADDRESS` | A literal or DNS destination is blocked by address policy. |
| `DNS` | Resolution fails or returns invalid/empty answers. |
| `CONNECTION` | Approved connection attempts fail or a transport error occurs. |
| `TLS` | TLS identity or trust verification fails. |
| `REDIRECT` | The redirect header is invalid or the hop attempts an HTTPS-to-HTTP downgrade. A rejected destination can instead return a URL or policy error. |
| `REDIRECT_LIMIT` | The configured redirect limit is reached. |
| `TIMEOUT` | The total request deadline expires. |
| `ABORTED` | The caller's signal cancels the request. |
| `RESPONSE_LIMIT` | Decoded response bytes exceed the configured maximum. |
| `RESPONSE_ENCODING` | The response uses an unsupported or invalid content encoding. |
| `RESPONSE_PROTOCOL` | The HTTP response is malformed, truncated or incomplete. |

The complete error-code union is in [`src/errors.ts`](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/packages/ts/src/errors.ts).

## Tested security behavior

Each row links to regression evidence in the source repository. These controlled tests support the behavior they exercise; they do not establish that every OS, resolver, network, or application deployment is secure.

| Behavior exercised | Evidence |
| --- | --- |
| URL and numeric-address normalization, special-address policy, rejection before I/O | [URL tests](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/packages/ts/test/validate-url.test.mjs), [IP tests](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/packages/ts/test/ip.test.mjs), [ADR 0002](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/docs/decisions/0002-network-policy-and-limits.md) |
| DNS answer validation, approved-peer use, and mixed-answer policy | [Resolver tests](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/packages/ts/test/resolver.test.mjs), [fetch tests](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/packages/ts/test/fetch.test.mjs) |
| TLS hostname, SNI, and certificate-trust checks on local servers | [Transport tests](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/packages/ts/test/transport.test.mjs) |
| Redirect revalidation, downgrade rejection, and no credentials on outbound hops | [Fetch tests](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/packages/ts/test/fetch.test.mjs), [transport tests](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/packages/ts/test/transport.test.mjs), [ADR 0003](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/docs/decisions/0003-phase-two-request-options.md) |
| Decoded size bounds, request deadline, and response-header handling | [Transport tests](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/packages/ts/test/transport.test.mjs), [ADR 0005](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/docs/decisions/0005-response-content-length.md) |
| Caller headers and unsupported options rejected before I/O | [Option tests](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/packages/ts/test/options.test.mjs), [ADR 0003](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/docs/decisions/0003-phase-two-request-options.md) |
| Redacted public errors for resolver and request failures | [Fetch tests](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/packages/ts/test/fetch.test.mjs), [`src/errors.ts`](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/packages/ts/src/errors.ts) |

## Boundaries and limitations

- This is not a WAF, an inbound-request filter, an authorization system, or a general-purpose proxy. It only governs requests made through `safeFetch`.
- Version 0.1.0 supports `GET` and `HEAD`; it does not support `POST`, request bodies, or caller-provided headers.
- The client connects directly and ignores proxy environment variables. Transparent proxies, network address translation, service meshes, and egress routing can alter the effective path. See the [transport tests](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/packages/ts/test/transport.test.mjs).
- The built-in NAT64 rule covers the well-known prefix. Operators must configure their own supported RFC 6052 prefix layouts; unknown DNS64/NAT64 or private translation paths require network-specific controls. See [ADR 0002](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/docs/decisions/0002-network-policy-and-limits.md).
- It cannot make a public relay safe, limit total application concurrency or aggregate memory, validate fetched content, or replace outbound firewall/egress policy. Read the [security model](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/docs/SECURITY_MODEL.md) and [full design limits](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/docs/ai/THREAT_MODEL.md#residual-risks-and-exclusions).

## When to use this library

Use it when an application must fetch a user-controlled URL and needs a Node.js API that owns URL checks, per-hop destination validation, connection pinning, and response bounds. This library does not replace application-specific authorization, rate/concurrency limits, content validation, or network egress controls.

## Project status

Version 0.1.0 is not published. This pre-1.0 API and its policy defaults may change. The Python port lives in the same repository, is also unpublished and is not included in this package.

- [FAQ](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/docs/FAQ.md)
- [Security policy](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/SECURITY.md)
- [Changelog](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/CHANGELOG.md)
