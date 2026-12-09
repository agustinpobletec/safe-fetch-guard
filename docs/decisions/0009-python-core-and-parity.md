# ADR 0009 — Python core and parity

Status: Accepted design. Implementation evidence is tracked in STATE.md.

## Decision

Ship a synchronous, standard-library-only core under packages/py/src/safe_fetch_guard. Target CPython 3.11 through 3.15, with 3.10 as an advisory source compatibility check. The package requires Python >=3.11. Verify interpreter availability in CI.

| TypeScript | Python | Contract |
| --- | --- | --- |
| validateUrl | validate_url | Pure validation |
| safeFetch | safe_fetch | Synchronous buffered response in Python |
| SafeFetchError | SafeFetchError | Stable code and redacted message |
| maxRedirects | max_redirects | 3 by default |
| timeoutMs | timeout_ms | 5000 by default |
| maxResponseBytes | max_response_bytes | 1048576 decoded bytes |
| mixedDnsAnswers | mixed_dns_answers | Reject mixed answers by default |
| method | method | GET by default, HEAD also supported |
| headers | headers | Presence always rejected |
| signal | signal | Native cancellation adapted to a threading.Event |

Check raw authority before urllib.parse, which can discard controls. Normalize numeric hosts using the shared numeric grammar before classification. Apply WHATWG path and query serialization explicitly. Reject non-ASCII authority when equivalent IDNA processing cannot be established. Python's built-in IDNA codec is not a substitute for WHATWG host processing.

Resolve each DNS name once per hop in bounded workers. A native resolver may finish after expiry, but workers only return answers and cannot dial. Use one monotonic deadline through all reads. Dial an approved numeric sockaddr with a family-specific socket. Retry only TCP failures before sending. Wrap with a verifying client SSL context and the original hostname; supply a canonical literal for IP SAN verification without DNS-name SNI. Rebuild fixed headers at each hop. Reject downgrade before resolution. Ignore proxy environment variables.

Enforce aggregate response header and decoded output limits. Stream gzip and zlib-wrapped deflate with bounded output, validate stream endings and account for every concatenated gzip member. Remove Content-Length per ADR 0005. Python omits br from Accept-Encoding and rejects Brotli responses because zlib does not implement Brotli.

## Alternatives and consequences

Requests and httpx adapters are deferred until tests verify identical destination control, TLS, redirect and resource limits. Async is outside v1. A third-party WHATWG parser and Brotli decoder would increase runtime dependencies. The synchronous interface and conservative authority rejection must appear in the parity report.

Use exact development pins for coverage.py (separate line and branch gates), mypy (public types), Ruff (lint and format) and a build backend. Record exact versions and verify installability across the matrix before packaging. No tool belongs in runtime requirements.

Compare both runners' actual traces against fixture expectations and each other. CI must validate loopback and TLS before transport guarantees are documented.
