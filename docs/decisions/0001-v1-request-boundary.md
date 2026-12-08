# 0001 Own the complete outbound request

Status: accepted as amended by [0002](0002-network-policy-and-limits.md), 2026-12-08. Owner: project maintainer. Specification: [DESIGN.md](../../DESIGN.md).

The wrapper owns parsing, policy, resolution, numeric connection, TLS identity, redirects and response completion. Use Node core HTTP(S) in Phase 2. The pure validator accepts raw strings and cannot issue a reusable DNS authorization. Keep the hard-deny policy in force even for allowlisted names. Implement a separate IP parser and use the standard URL grammar.

Alternatives considered: URL preflight followed by ordinary fetch lacks a binding between validation and the peer. A user-supplied dispatcher or proxy puts that guarantee outside the package. A general streaming Fetch replacement makes the deadline, decompression and caller-visible completion contract harder to verify. A completely custom URL grammar increases the cross-language differential surface.

Consequences: GET and HEAD only, connection setup on each hop, possible false denials on mixed answers and translated networks, bounded buffering before return. Optional Python adapters must meet the same socket and identity gates. Revisit pooling or streaming in a separate ADR.

Verification: controlled resolver and TLS integration must observe the numeric peer, original certificate identity and authority, including redirects and error paths, on every supported runtime. Until that evidence exists transport behavior remains unverified.
