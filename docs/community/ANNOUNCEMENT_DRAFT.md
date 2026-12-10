# Announcement draft: safe-fetch-guard 0.1.0

> **UNPUBLISHED DRAFT. DO NOT POST.** This text has not been authorized for publication. It must not be posted, sent, or shared externally until the owner explicitly approves it. The package is not published to npm, and the Python port is not published either. Placeholders in square brackets must be resolved before any use.

## Short version

`safe-fetch-guard` is a defensive TypeScript library for Node.js services that fetch URLs supplied by users. It offers a pure URL validator and a guarded HTTP fetch that checks destinations, connects to an approved IP address, revalidates redirects, and bounds time and response size. Version 0.1.0 is pre-release and has not been published.

## What the library does

Each claim below is backed by the linked repository evidence.

- **Pure URL validation.** `validateUrl` is synchronous and performs no DNS or network I/O. It checks syntax, policy, and IP literals. Evidence: [README](../../README.md) and [URL tests](../../packages/ts/test/validate-url.test.mjs).
- **Guarded fetch.** `safeFetch` resolves each hop, validates the answer snapshot, and connects only to an approved peer address while keeping the original host for Host and TLS identity. Evidence: [security model controls table](../SECURITY_MODEL.md), [resolver tests](../../packages/ts/test/resolver.test.mjs), [fetch tests](../../packages/ts/test/fetch.test.mjs), [transport tests](../../packages/ts/test/transport.test.mjs).
- **Per-hop redirect checks.** Every redirect target is validated before another connection opens. At most three redirects are followed, and HTTPS-to-HTTP downgrades are rejected. Evidence: [security model](../SECURITY_MODEL.md) and [ADR 0003](../decisions/0003-phase-two-request-options.md).
- **Bounds.** A total deadline (default 5,000 ms, range 1 to 120,000) and a decoded response-size limit (default 1 MiB, range 1 to 64 MiB) apply. Evidence: [README options table](../../README.md), [option tests](../../packages/ts/test/options.test.mjs) and [transport tests](../../packages/ts/test/transport.test.mjs).
- **Stable error codes.** Failures expose a `SafeFetchError` with a stable `code`. Messages omit raw URLs, DNS answers, IP addresses, headers, paths, and query strings. Evidence: [README error table](../../README.md) and [error definitions](../../packages/ts/src/errors.ts).
- **Module formats and runtime.** ESM and CommonJS builds with declarations. The public surface is exactly `safeFetch`, `validateUrl`, and `SafeFetchError`. Evidence: [public API test](../../packages/ts/test/public-api.test.mjs) and [CI matrix](../../.github/workflows/ci.yml) for Node.js 22, 24, and 26.
- **No runtime dependencies.** The documentation gate fails if the TypeScript package declares a runtime dependency. Evidence: [check-docs](../../scripts/check-docs).
- **Python port (unpublished).** A standard-library CPython 3.11+ port with optional `requests` and `httpx` adapters. Shared fixtures compare its decisions and error codes with the TypeScript reference; they do not compare wire behaviour, and there are known differences, for example no Brotli decoding. Evidence: [Python README](../../packages/py/README.md#known-differences) and [ADR 0009](../decisions/0009-python-core-and-parity.md).

## Limits to state plainly

- Only `GET` and `HEAD` are supported. Request bodies and caller-supplied headers are rejected with `INVALID_POLICY`. Evidence: [README options](../../README.md).
- The client connects directly and ignores proxy environment variables. Transparent proxies, NAT, service meshes, and egress routing can change the effective path. Evidence: [README boundaries](../../README.md) and [transport tests](../../packages/ts/test/transport.test.mjs).
- The default NAT64 rule covers only the well-known prefix. Operator-specific prefixes must be configured. Evidence: [ADR 0002](../decisions/0002-network-policy-and-limits.md).
- The library is not a WAF, an inbound filter, an authorization system, a rate limiter, a concurrency or memory budget, or a content validator. Egress firewall policy remains the operator's responsibility. Evidence: [security model](../SECURITY_MODEL.md).
- The API is pre-1.0 and may change. Policy defaults may change before 1.0.

## Call to action (draft)

[Owner to decide: link to the repository, the install command after publication, and how to report security issues.] Security reports must follow the [security reporting policy](../../SECURITY.md), not public issues. Contributions are welcome through the scoped issues listed in [SCOPED_ISSUES.md](SCOPED_ISSUES.md) once those issues are approved.

## Before publication, the owner must confirm

- Publication is authorized and the npm package has been published and verified ([owner checklist](../ai/PHASE_7_OWNER_CHECKLIST.md)).
- Private vulnerability reporting is enabled and [SECURITY.md](../../SECURITY.md) says so; on 2026-12-10 the channel was not active.
- The byline and the channel where this text would appear.
- Whether the Python port is announced in the same post or later.
- That every claim above still matches the release commit, because the tests may change.
- That no adoption figures are added. This draft contains none and must not gain any without verified, dated, sourced data.
