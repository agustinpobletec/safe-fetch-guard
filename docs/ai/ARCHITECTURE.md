# Architecture

Phase 1 proposal. See the [transport contract](../../DESIGN.md#connect-and-read) and [decision record](../decisions/0001-v1-request-boundary.md).

| Component | Responsibility |
| --- | --- |
| URL parser | Extract scheme, authority, effective port and hostname. Reject ambiguous inputs and userinfo. |
| Address classifier | Normalize numeric spellings and classify IPv4, IPv6 and translated addresses against a versioned range policy. |
| Policy evaluator | Apply defaults and configured restrictions consistently to literals, DNS answers and redirects. |
| Resolver | Return one snapshot of the candidate addresses for this hop. Provide a deterministic test seam. |
| Pinned connector | Open the socket to an approved numeric peer. Preserve HTTP Host and original TLS verification identity, including SNI for DNS names. |
| Request coordinator | Own redirect decisions, cancellation, deadlines, body limits and typed failures. |

## Per-hop flow

1. Parse and normalize the URL, then run the pure policy checks. Reject before performing I/O on failure.
2. Classify a literal directly. For a DNS name, resolve one snapshot and validate candidate addresses. Default to rejecting a mixed set. Filter mode discards denied peers before dialing.
3. Select an approved address and pass the numeric peer and original authority separately to the connector. Require the connector to avoid independent DNS resolution and automatic redirects.
4. For a redirect, close or cancel the prior body, resolve a relative Location against the current URL, decrement the hop budget and restart at step 1. Rebuild library-generated headers for the current authority.
5. Read the accepted response within the remaining deadline and byte budget. On failure release resources and return a redacted error.

The design specifies fail-closed resolution, fallback only within the approved snapshot, fresh direct connections and a decoded-body limit. Transport behavior needs an observable peer-level test before a protection claim can ship.
