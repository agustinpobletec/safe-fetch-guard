# Security model

`safe-fetch-guard` is designed for a server that fetches a URL controlled in whole or part by an untrusted user. Its job is to make the destination and request path explicit at the library boundary. It is not a general-purpose application security product.

## Assets and trust boundaries

The protected assets are the application's reachable network services, credentials available to them, and sensitive response or diagnostic data. The main trust boundaries are:

1. URL text to parsed/canonical policy input.
2. DNS answers to the numeric peer actually connected.
3. Redirect responses to the next independently checked hop.
4. Upstream response bytes to bounded, sanitized output.

The operator still trusts the OS resolver, runtime, certificate store, kernel and configured network routing. See the complete [threat model](ai/THREAT_MODEL.md) and [approved design](../DESIGN.md#users-and-trust-boundary).

## Controls with regression evidence

| Boundary | Behavior exercised | Evidence |
| --- | --- | --- |
| Parsing and address policy | Reject ambiguous URL forms and blocked literals; normalize public IP spellings consistently | [URL tests](../packages/ts/test/validate-url.test.mjs), [IP properties and tests](../packages/ts/test/ip.property.test.mjs), [ADR 0002](../docs/decisions/0002-network-policy-and-limits.md) |
| DNS and connection | Validate the answer snapshot, reject mixed answers by default, and use only approved peers | [Resolver tests](../packages/ts/test/resolver.test.mjs), [fetch tests](../packages/ts/test/fetch.test.mjs), [transport tests](../packages/ts/test/transport.test.mjs) |
| TLS | Verify hostname/SNI and certificate trust using controlled local test certificates | [Transport tests](../packages/ts/test/transport.test.mjs) |
| Redirects and credentials | Revalidate every hop, reject HTTPS downgrade before next lookup, and rebuild library-owned headers without credentials | [Fetch tests](../packages/ts/test/fetch.test.mjs), [transport tests](../packages/ts/test/transport.test.mjs), [ADR 0003](../docs/decisions/0003-phase-two-request-options.md) |
| Resource limits and diagnostics | Bound decoded body size and total time; expose stable errors without raw DNS/address details | [Transport tests](../packages/ts/test/transport.test.mjs), [fetch tests](../packages/ts/test/fetch.test.mjs), [ADR 0005](../docs/decisions/0005-response-content-length.md) |

These are assertions from isolated tests and the CI matrix, not a proof against every platform, resolver implementation, network topology, or consuming application.

## Out of scope and residual risks

- It only governs requests routed through `safeFetch`; other clients and inbound requests are unaffected.
- `POST`, caller-provided headers and request bodies are unsupported in version 0.1.0.
- Transparent proxies, network address translation, service meshes, custom DNS64/NAT64 prefixes, public relays and environment-specific service routes can change effective reachability.
- The default NAT64 policy cannot identify every operator-specific translation prefix. Configure documented prefixes and enforce egress restrictions for unknown routes.
- The library does not provide application authentication, rate limiting, aggregate concurrency/memory budgets, response-content validation, or a WAF.
- Resolver capacity is shared per process. Python runs at most 16 concurrent lookups, and a lookup the operating system never completes keeps its slot after the request times out; Node.js resolves on its shared libuv pool. Slow or hostile DNS can delay unrelated requests, so limit concurrency for untrusted URLs.
- `validateUrl` performs no DNS or I/O; its result alone must not be used to authorize a later request through another client.

The [full design](../docs/ai/THREAT_MODEL.md#residual-risks-and-exclusions), [API spec](ai/API_SPEC.md), and [threat model](ai/THREAT_MODEL.md) provide additional detail. The [security reporting policy](../SECURITY.md) describes scope and current reporting availability.
