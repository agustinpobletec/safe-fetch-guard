# 0002 Translated addresses, pinned fallback and decoded budgets

Accepted 2026-12-08 by the project owner. Amends [0001](0001-v1-request-boundary.md). The normative contract and acceptance cases are in [DESIGN.md](../../DESIGN.md).

Blanket NAT64 rejection prevents legitimate DNS64 use. Classify the embedded IPv4 while enforcing outer IPv6 deny rules and retaining the original IPv6 dial target. Recognize mapped addresses and the well-known NAT64 prefix. Network-specific translation requires an explicitly configured RFC 6052 layout. The default mixed-answer policy rejects the hop. An operator can select filtering to discard denied peers before any socket is opened.

A single-peer policy can needlessly fail a multihomed service. Fallback uses only unused approved peers from the same snapshot, for connection establishment failures under the original deadline. DNS, dialing, TLS, redirects and decoding share that budget. TLS verification failures are terminal.

Use direct connections independent of proxy environment settings. Rebuild allowed headers on every redirect and reject TLS downgrade. Bound decoded bytes to protect consumers of compressed responses. Reject ambiguous and scoped IPv6 before dialing.

Keep GET/HEAD, 5 seconds, 1 MiB and three redirects. Support Node 22/24/26 and Python 3.11+ officially. Python 3.10 is a non-blocking CI observation. Competitor behavior with unresolved evidence stays in research until reproduced in a versioned code test.

Verification requires public/blocked translated pairs, deterministic resolution and connection failure, scoped-literal rejection, redirect credential and downgrade checks, proxy isolation and compressed-body boundary checks. Runtime verification is pending.
