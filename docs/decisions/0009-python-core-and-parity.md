# ADR 0009: Python core and optional requests/httpx adapters

- Status: Accepted for Phase 6
- Date: 2026-12-09

## Context

The TypeScript package is the reference implementation. Phase 6 must reproduce its approved decisions in a standard-library-only Python package and offer integrations for callers that already use `requests` or `httpx`. The core must stay dependency-free, while adapters must not create a second DNS lookup, implicit proxy, cookie jar, automatic redirect chain or retry behavior. Python's standard library does not implement Brotli.

## Decision

Ship a synchronous, standard-library-only core under `packages/py/src/safe_fetch_guard`. Target CPython 3.11 through 3.15, with 3.10 as a non-blocking source compatibility check. The distribution requires Python >=3.11.

| TypeScript | Python | Contract |
| --- | --- | --- |
| `validateUrl` | `validate_url` | Pure validation |
| `safeFetch` | `safe_fetch` | Synchronous buffered response |
| `SafeFetchError` | `SafeFetchError` | Stable code and redacted message |
| `maxRedirects` | `max_redirects` | 3 by default |
| `timeoutMs` | `timeout_ms` | 5000 by default |
| `maxResponseBytes` | `max_response_bytes` | 1048576 decoded bytes |
| `mixedDnsAnswers` | `mixed_dns_answers` | Reject mixed answers by default |
| `method` | `method` | GET by default, HEAD also supported |
| `headers` | `headers` | Presence always rejected |
| `signal` | `signal` | Native cancellation adapted to a `threading.Event` |

Check the raw authority before `urllib.parse`, which can discard controls. Normalize numeric hosts using the shared numeric grammar before classification. Apply the documented path and query serialization explicitly. Reject non-ASCII authority when equivalent IDNA processing cannot be established. Python's built-in IDNA codec is not a substitute for WHATWG host processing.

Resolve each DNS name once per hop in bounded workers. A native resolver may finish after expiry, but workers only return answers and cannot dial. Use one monotonic deadline through every read. Dial an approved numeric sockaddr with a family-specific socket. Retry only TCP failures before sending. Wrap with a verifying client SSL context and the original hostname; supply a canonical literal for IP SAN verification without DNS-name SNI. Rebuild fixed headers at each hop. Reject downgrade before resolution. Ignore proxy environment variables.

Enforce aggregate response header and decoded output limits. Stream gzip and zlib-wrapped deflate with bounded output, validate stream endings and account for every concatenated gzip member. Remove `Content-Length` per ADR 0005. Python omits `br` from `Accept-Encoding` and rejects Brotli responses because zlib does not implement Brotli. This is the only approved wire-level divergence from the TypeScript transport; fixture decisions and error codes remain identical.

### Optional adapters

Expose `safe_fetch_guard.adapters.requests.safe_fetch_requests` and `safe_fetch_guard.adapters.httpx.safe_fetch_httpx`. Each adapter validates and fetches through the same core `safe_fetch` guarded transport, then returns the client library's native response object (`requests.Response` or `httpx.Response`). The client library is imported only inside the adapter call, so the core remains importable without either package and neither package becomes a required runtime dependency.

Adapters never delegate networking to the client library. Therefore caller-configured proxies, cookies, authentication headers, automatic redirects and retries cannot affect the request. Redirect handling, method restrictions, header generation, TLS identity, DNS pinning and bounds stay under the core contract. `requests` and `httpx` are declared as optional extras and pinned only in the development requirements used for verification.

## Alternatives

- Reuse `requests`/`httpx` transport adapters: rejected because equivalent per-hop pinning, TLS identity and bounds would need a separate proof and risk implicit proxies, cookies or redirects.
- Bundle a third-party WHATWG parser or Brotli decoder: rejected to keep runtime dependencies at zero. The conservative authority rejection and Brotli omission are recorded consequences.
- Async Python API: outside v1.
- Defer adapters entirely: rejected because Phase 6 exit criteria include optional integrations and adapter checks.

## Consequences and verification

- The core is synchronous and returns a buffered response. The Python response exposes the final validated URL after redirects; adapters use it for `Response.url`. Callers needing streaming or async behavior are outside v1.
- Brotli responses raise `RESPONSE_ENCODING`; identity, gzip and deflate are supported and bounded.
- Adapter results expose the native response API (`status_code`, `body`/`content`, `headers`, `text`, `json`) while networking stays pinned by the core.
- The parity runner compares both implementations by fixture ID, actual DNS/transport traces, defaults, options and error messages. Adapter tests use deterministic response doubles and local loopback transport checks; no fixture-provided destination is contacted.
- Record tested CPython, `requests` and `httpx` versions in `docs/ai/STATE.md`. Packaging checks install the core wheel and sdist in clean environments without the optional clients.
