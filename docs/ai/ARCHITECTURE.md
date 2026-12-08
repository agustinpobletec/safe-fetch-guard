# Architecture

**Draft subject to Phase 1.** Module names describe responsibilities. No implementation or final transport choice exists.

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
2. Classify a literal directly. For a DNS name, resolve one snapshot and validate candidate addresses. The draft policy rejects a mixed public/blocked answer set.
3. Select an approved address and pass the numeric peer and original authority separately to the connector. Require the connector to avoid independent DNS resolution and automatic redirects.
4. For a redirect, close or cancel the prior body, resolve a relative Location against the current URL, decrement the hop budget and restart at step 1. Specify sensitive header forwarding in the Phase 1 ADR.
5. Read the accepted response within the remaining deadline and byte budget. On failure release resources and return a redacted error.

Phase 1 must settle DNS failure behavior, address selection and retries, proxy and pooling policy, treatment of compressed responses, and transport support for each runtime. Transport behavior needs an observable peer-level test before a protection claim can ship.
