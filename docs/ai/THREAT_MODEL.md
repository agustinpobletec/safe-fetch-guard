# Threat model

Phase 1 model. Control details and acceptance gates are in [DESIGN.md](../../DESIGN.md). The asset at risk is the service's network reach and any confidential data obtainable through that reach. An untrusted submitter may influence a URL, hostname, DNS answers, redirect chain or response stream. Trust boundaries lie between parsing and policy, DNS and connection, and transport and the caller.

| Threat | Required control | Evidence to collect |
| --- | --- | --- |
| Alternate decimal, octal, hexadecimal or abbreviated IP spelling | Classify the normalized numeric address and fail closed on ambiguous input | Publicly documented equivalent forms receive the same policy result |
| IPv6 scope and translation | Classify native and mapped addresses, examine embedded IPv4 in supported NAT64 prefixes, specify handling of scoped literals and unknown translation prefixes | Boundary tests for public and blocked subranges in both families |
| Cloud metadata and internal infrastructure | Deny loopback, private, link-local, multicast, reserved and metadata routes by default, including any documented exceptions outside those ranges | Offline fixtures tied to range registries or provider documentation |
| DNS rebinding or mixed answers | Resolve once per hop, check the answer set, pin the connection, prohibit implicit second lookups | Fake resolver and instrumented transport establish the peer actually contacted |
| Redirect to a prohibited destination | Disable automatic redirects and apply the full policy to each resolved Location | Denied hop opens no socket, hop budget terminates loops |
| Unexpected protocol, port or URL userinfo | Enforce allowlists and reject userinfo before DNS | Pure validator rejects invalid inputs with a stable error code |
| Oversized, stalled or sensitive responses | Bound elapsed time and bytes exposed to the caller, cancel outstanding reads and redact diagnostics | Slow, truncated and over-limit streams produce bounded failures |

## Residual risks and exclusions

An approved public service can relay traffic elsewhere. Split-horizon DNS, custom NAT64 prefixes, transparent proxies and infrastructure routing may change the real destination. The proposed transport uses direct, per-hop connections. The operator must identify network-specific translation and service routes. TLS, network egress rules and safe downstream use remain independent requirements. Browser transport, vulnerability scanning, validation of response content and detection of every provider-specific metadata service are outside this model.
