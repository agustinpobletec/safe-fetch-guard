# FAQ

## What does `validateUrl` do?

It synchronously checks URL syntax, supported schemes and ports, configured host rules, and literal IP policy. It does not resolve DNS or authorize a later request. Use `safeFetch` for an actual outbound request; it repeats validation and checks each DNS/redirect hop. See the [API contract](../DESIGN.md#public-contract) and [validation tests](../packages/ts/test/validate-url.test.mjs).

## Can I send POST requests or custom headers?

Not in version 0.1.0. Only `GET` and `HEAD` are accepted, and the `headers` option is rejected even when its own property value is `undefined`. This prevents callers from forwarding credentials or changing the transport-owned request headers. See [ADR 0003](../docs/decisions/0003-phase-two-request-options.md) and [option tests](../packages/ts/test/options.test.mjs).

## Does it use my HTTP proxy?

No. The transport connects directly and ignores proxy environment variables. A transparent proxy, service mesh, NAT, or network egress layer can still change routing; assess that path separately. See the [transport design](../DESIGN.md#connect-and-read) and [proxy regression](../packages/ts/test/transport.test.mjs).

## What about DNS rebinding and mixed DNS answers?

The transport obtains a DNS answer snapshot per hop, validates the answer set, and connects to an approved numeric peer. Mixed answers are rejected by default; `mixedDnsAnswers: "filter"` is an explicit opt-in that removes denied addresses. The controlled resolver and transport tests exercise these paths: [resolver tests](../packages/ts/test/resolver.test.mjs) and [fetch tests](../packages/ts/test/fetch.test.mjs).

## Does the built-in policy support my private NAT64 prefix?

Only the well-known translation prefix is built in. Configure a supported RFC 6052 prefix with `nat64Prefixes` when your network uses another layout, and test that network's routing and embedded-address policy. Unknown or local translation behavior remains an operator responsibility. See [ADR 0002](../docs/decisions/0002-network-policy-and-limits.md) and the [translation tests](../packages/ts/test/ip.test.mjs).

## Is it a WAF or complete SSRF protection?

No. It controls calls made through this library; it does not protect inbound routes, other HTTP clients, public relays, network routing, application authorization, concurrency, or response-content processing. Combine it with application-specific controls and network egress restrictions. See the [security model](SECURITY_MODEL.md).

## Which Node versions are supported? Is it published?

The package declares Node 22, 24, and 26 and the CI workflow tests those versions. The current package version is 0.1.0 and is not published. Pre-1.0 APIs and defaults can change. See [package metadata](../packages/ts/package.json), [CI](../.github/workflows/ci.yml), and the [changelog](../CHANGELOG.md).

## How do I report a suspected vulnerability?

Do not post exploit details, private URLs, or credentials in a public issue. Follow [SECURITY.md](../SECURITY.md); it explains the current private-repository limitation and reporting prerequisites.
