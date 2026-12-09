# 0005 Strip upstream Content-Length from returned responses

Status: accepted, 2026-12-08. Decision owner: project maintainer.

The independent Phase 2 review found that identity responses retained the upstream `Content-Length` while compressed responses removed it. `safeFetch` returns a newly constructed, fully buffered `Response`, so transport framing metadata is not needed to construct the result. The decoded-byte limit is enforced from bytes actually read, never from this header. See [DESIGN.md](../../DESIGN.md#connect-and-read).

## Options

1. **Preserve `Content-Length` for identity responses only.** This retains a valid representation length when the body was not transformed and may help callers. It creates a coding-dependent header contract and trusts upstream framing metadata in a synthetic response; future transformations could make the value stale.
2. **Strip upstream `Content-Length` from every returned response.** This provides one consistent rule and prevents callers from treating untrusted transport framing as authoritative metadata. Callers lose the convenient upstream length for identity bodies, but the body is already bounded and buffered.

## Decision and consequences

Choose option 2. Always omit the upstream `Content-Length`, regardless of content coding. Continue to count actual decoded output incrementally and preserve the returned body. This does not change request framing or the response-size limit.

## Verification

An offline local-server test sends an identity response with `Content-Length`, verifies the body is returned and asserts the header is absent. Existing compressed-response boundary tests continue to assert that the original length is absent after decoding.
