# ADR 0011: Parity rules tightened after the adversarial review

- Status: Accepted
- Date: 2026-12-09
- Owner: repository maintainer

## Context

A differential and adversarial review of both packages found places where one language accepted what the other rejected, where a truncated or malformed response was returned as successful, and where `safeFetch` could drop a caller's policy rule. The error contract did not say which code wins in several of these cases.

## Decision

Both languages apply these rules.

- A host that still ends in a dot after one final dot is removed is `HOST`.
- U+0085 and lone surrogates in URL or redirect text are rejected.
- Forbidden host code points and ports above 65535 are `INVALID_URL`.
- A final status outside 200-599, and any 101, is `RESPONSE_PROTOCOL`. Interim 102-199 responses are skipped under the same deadline.
- A message that is cut off, reset or mis-framed is `RESPONSE_PROTOCOL`, including when no response byte arrived.
- With intact framing, a corrupt, empty, truncated or surplus-bearing content coding is `RESPONSE_ENCODING`.
- When a body is both mis-framed and badly coded, framing wins. The check reads at most `maxResponseBytes` further encoded bytes before reporting `RESPONSE_ENCODING`.
- The only accepted `Transfer-Encoding` is a single `chunked`.
- Dial failures stay `CONNECTION` and handshake failures stay `TLS`.
- A policy value that `validateUrl` rejects is also rejected by `safeFetch`.

A `Transfer-Encoding` of `chunked` followed by a tab is also `RESPONSE_PROTOCOL` in both. Node trims the tab from the header it exposes, but its parser has already framed the body until close, so the reference inspects the raw response head. That inspection also refuses any status line other than `HTTP/x.y`, which covers the `RTSP` and `ICE` lines Node accepts, and a head larger than 128 KiB on the wire, because Node's limit does not count whitespace padding. The transport also keeps Node's strict parser even when the process enables the lenient one.

## Alternatives considered

- Report corrupt codings as `RESPONSE_PROTOCOL`: rejected because the public documentation defines `RESPONSE_ENCODING` as unsupported or invalid content encoding.
- Accept the extra text characters in Python instead of rejecting them in TypeScript: rejected because the stricter rule is the safe direction.

## Known divergences left open

- Python rejects ASCII `xn--` labels that TypeScript accepts. It fails closed; see [ADR 0012](0012-python-rejects-unverified-idn-labels.md).
- Python rejects, and TypeScript accepts, surplus bytes that have already arrived after a complete response, a bare line feed before the status line, an empty chunk extension name.
- Python rejects Brotli ([ADR 0009](0009-python-core-and-parity.md)).
- The 16 KiB header limit is counted differently. Python counts every raw byte of every head, interim heads included. Node does not count padding or line bytes the same way and does not add interim heads, so TypeScript accepts some responses that Python rejects.
- A reset that arrives immediately after a complete response, and a body that is both badly coded and mis-framed near the `maxResponseBytes` drain limit, can give different codes depending on packet timing.

## Consequences

Some responses and URLs that were accepted before are now rejected. Nothing has been published, so no released behavior changes.
