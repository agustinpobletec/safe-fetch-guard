# Provisional API specification

Draft contract for design review. The signatures describe intended behavior and do not imply that a package exists.

```ts
declare function validateUrl(input: string | URL, policy?: UrlPolicy): ValidatedUrl
declare function safeFetch(input: string | URL, options?: SafeFetchOptions): Promise<Response>
```

Validation is synchronous and pure. A successful result contains canonical URL components and, for literals, an address classification. Success for a hostname only establishes that the URL passes static policy. Each safeFetch call must independently apply its policy and validate the destination during connection.

| Proposed option | Contract to finalize |
| --- | --- |
| allowedSchemes, allowedPorts | Explicit finite sets, with a documented default HTTP(S) scheme and port policy |
| allowlist, denylist | Define accepted rule types, canonical matching, conflicts and whether any default denial can be overridden |
| maxRedirects | Nonnegative hop budget reapplied with full destination checks |
| timeoutMs, maxResponseBytes | Positive finite bounds, shared deadline and a specified response byte accounting layer |
| signal | Caller cancellation stops active work and releases transport resources |

Use a typed SafeFetchError with a stable machine-readable code. Proposed categories cover invalid input, disallowed scheme or port, credentials, blocked destination, DNS failure, connection failure, redirect limit, timeout, cancellation and size limit. Redact raw URLs, query strings, credentials, response bodies and resolver details from public messages and serialized errors.

Phase 1 must choose concrete defaults, response streaming semantics, supported request methods and the public result representation. The Python port should preserve the decisions, error categories and fixture outcomes through idiomatic Python names.
