# Architecture for contributors

The TypeScript package separates parsing and policy from DNS and transport so that untrusted input is rejected before I/O, and so each network hop can be checked independently. The [approved design](../DESIGN.md) and [ADR index](decisions/INDEX.md) are the detailed contract; the map below points to current implementation files.

## Module map

| Path | Responsibility | Focused tests |
| --- | --- | --- |
| [`packages/ts/src/index.ts`](../packages/ts/src/index.ts) | Public ESM/CJS exports; keeps internal resolver and transport details private | [`public-api.test.mjs`](../packages/ts/test/public-api.test.mjs) |
| [`packages/ts/src/errors.ts`](../packages/ts/src/errors.ts) | Stable redacted error codes and public messages | [`fetch.test.mjs`](../packages/ts/test/fetch.test.mjs) |
| [`packages/ts/src/options.ts`](../packages/ts/src/options.ts) | Validate and snapshot request options before asynchronous work | [`options.test.mjs`](../packages/ts/test/options.test.mjs) |
| [`packages/ts/src/ip.ts`](../packages/ts/src/ip.ts) | Parse IP addresses/prefixes and classify special ranges and translation layouts | [`ip.test.mjs`](../packages/ts/test/ip.test.mjs), [`ip.property.test.mjs`](../packages/ts/test/ip.property.test.mjs) |
| [`packages/ts/src/policy.ts`](../packages/ts/src/policy.ts) | Canonicalize URLs, apply host/address policy, resolve redirect references | [`validate-url.test.mjs`](../packages/ts/test/validate-url.test.mjs), [`policy.test.mjs`](../packages/ts/test/policy.test.mjs) |
| [`packages/ts/src/resolver.ts`](../packages/ts/src/resolver.ts) | Validate a single DNS answer snapshot and select approved numeric peers | [`resolver.test.mjs`](../packages/ts/test/resolver.test.mjs) |
| [`packages/ts/src/transport.ts`](../packages/ts/src/transport.ts) | Direct pinned HTTP/TLS connection, request headers, decoding, response bounds | [`transport.test.mjs`](../packages/ts/test/transport.test.mjs) |
| [`packages/ts/src/fetch.ts`](../packages/ts/src/fetch.ts) | Coordinate validation, resolution, dialing, redirect hops, timeout and cancellation | [`fetch.test.mjs`](../packages/ts/test/fetch.test.mjs) |
| [`packages/ts/src/version.ts`](../packages/ts/src/version.ts) | Package version used in the owned User-Agent header | [`transport.test.mjs`](../packages/ts/test/transport.test.mjs) |
| [`fixtures/evasion/`](../fixtures/evasion/) | Language-neutral URL/address policy cases for TypeScript and the later Python port | [`fixtures.test.mjs`](../packages/ts/test/fixtures.test.mjs) |
| [`docs/examples/`](examples/README.md) | Standalone Express, Fastify and Next.js route-handler examples | [Syntax check](../scripts/check-docs) |

## `safeFetch` flow

1. `options.ts` rejects unknown or malformed settings and snapshots policy before the first `await`.
2. `policy.ts` parses the original URL text, rejects unsupported syntax/credentials/schemes/ports, canonicalizes the host, and applies host and literal-address policy.
3. `resolver.ts` resolves DNS names once per hop, validates the entire snapshot, rejects mixed results by default, and returns only approved numeric peers.
4. `fetch.ts` passes each approved peer plus the original URL authority to `transport.ts`. Only pre-request TCP dial failures can try another approved peer from that same snapshot.
5. `transport.ts` connects directly to the numeric peer, preserves the Host and TLS identity, owns the request headers, disables implicit redirect handling, and bounds response headers and decoded bytes.
6. `fetch.ts` revalidates each redirect before DNS or dialing, refuses HTTPS-to-HTTP, decrements the redirect budget, and enforces the total deadline/cancellation boundary.
7. `errors.ts` maps failures to fixed public messages and stable codes without exposing raw URL or resolver details.

## Where to add changes

- URL syntax or public address policy: start with `src/policy.ts` / `src/ip.ts`, add a neutral public-vector fixture where appropriate, and update parser/property tests.
- DNS decisions: change `src/resolver.ts`; prove accepted and rejected peers with injected resolver cases.
- Connection, TLS, headers, decoding, or socket cleanup: change `src/transport.ts`; add local-server assertions that observe the peer and protocol behavior.
- Redirect, timeout, cancellation, or error coordination: change `src/fetch.ts`; add deterministic injected-dependency tests and local transport coverage as needed.
- Public API/options: update `src/index.ts` and `src/options.ts`, package consumer tests, API documentation, and a numbered ADR when semantics change.
- Shared fixture semantics: read [`fixtures/evasion/AGENTS.md`](../fixtures/evasion/AGENTS.md) and the [fixture contract](../.github/skills/evasion-corpus-builder/references/fixture-contract.md) before adding cases.

Run `python scripts/check-all` from the repository root before handing off changes. Package-level commands are listed in [`packages/ts/AGENTS.md`](../packages/ts/AGENTS.md).

## Security invariants

| Invariant | Regression evidence |
| --- | --- |
| Parse and policy checks happen before DNS or connection. | [`validate-url.test.mjs`](../packages/ts/test/validate-url.test.mjs), [`fetch.test.mjs`](../packages/ts/test/fetch.test.mjs), [`options.test.mjs`](../packages/ts/test/options.test.mjs) |
| Numeric address forms share the same classification; mapped/NAT64 embeddings receive IPv4 policy. | [`ip.test.mjs`](../packages/ts/test/ip.test.mjs), [`ip.property.test.mjs`](../packages/ts/test/ip.property.test.mjs), [shared fixtures](../fixtures/evasion/translated-addresses.json) |
| DNS results are checked and the connection uses an approved numeric peer from that snapshot. | [`resolver.test.mjs`](../packages/ts/test/resolver.test.mjs), [`transport.test.mjs`](../packages/ts/test/transport.test.mjs), [`fetch.test.mjs`](../packages/ts/test/fetch.test.mjs) |
| TLS authenticates the original host; fallback is limited to pre-request dial failures. | [`transport.test.mjs`](../packages/ts/test/transport.test.mjs) |
| Each redirect is checked again; HTTPS downgrade is rejected and each hop uses only library-owned headers. | [`fetch.test.mjs`](../packages/ts/test/fetch.test.mjs), [`transport.test.mjs`](../packages/ts/test/transport.test.mjs) |
| Decoded body bytes and total request time are bounded; errors do not disclose internal DNS/IP details. | [`transport.test.mjs`](../packages/ts/test/transport.test.mjs), [`fetch.test.mjs`](../packages/ts/test/fetch.test.mjs), [ADR 0005](decisions/0005-response-content-length.md) |

Do not weaken these properties to simplify a test or example. A security-sensitive change must include a failing-before/fixed-after regression and any required design decision. Tests use synthetic inputs, injected DNS, and local servers; do not probe live targets.
