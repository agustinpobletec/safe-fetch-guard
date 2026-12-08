# Project brief

safe-fetch-guard is a proposed Apache-2.0 library for applications that fetch URLs influenced by users. Its first consumers are Node.js service developers building link previews, importers and webhook delivery. A later Python port targets equivalent integrations with requests and httpx.

## Version 1 scope

- Ship a pure URL validator and a guarded HTTP fetch with typed, redacted failures.
- Allow only configured schemes and ports. Reject embedded credentials. Normalize accepted IP spellings before deciding whether an address is permitted.
- Deny private, loopback, link-local, multicast, reserved and cloud metadata destinations by default in both address families. Classify IPv4-mapped IPv6 and NAT64 consistently with the embedded destination.
- Resolve each hop once, validate the result, pin the connection to the approved address and retain the original HTTP authority and TLS identity. Validate each redirect before opening another connection.
- Support explicit allow and deny policies, deadlines, redirect limits and bounded response bodies. Keep the core free of runtime dependencies.
- Deliver TypeScript with ESM, CommonJS and declarations first. Treat Python parity as a separate phase with optional, caller-installed HTTP clients.

## Boundaries and measures

Exclude scanning, offensive tooling, inbound request filtering, application authentication and protection for arbitrary sockets. Infrastructure egress controls remain the operator's responsibility.

Measure genuine dependent projects and registry downloads over time, external contributions and review turnaround. Track OpenSSF Scorecard findings and release evidence. Record data source, observation date and limitations. Never manufacture traffic or participation.
