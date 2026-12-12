# Public API specification

The approved Phase 1 API is defined in the [public contract](../../DESIGN.md#public-contract). It supersedes the bootstrap signatures. Both entry points accept raw strings. validateUrl is synchronous and performs no I/O. safeFetch owns the connection and resolves after final response validation and bounded buffering.

## Defaults and policy behavior

GET or HEAD only. POST is outside v1. Defaults are 5,000 ms including DNS, 1 MiB of decoded response bytes and three redirects. Node targets are 22/24/26. Python starts at 3.11 with non-blocking best-effort 3.10 CI.

UrlPolicy.mixedDnsAnswers accepts reject (default) or filter. Filter drops denied addresses. All-denied, invalid or empty answers always fail. The default fixture preset uses no overrides. UrlPolicy.nat64Prefixes adds explicitly configured RFC 6052 translation layouts. Apply IPv4 policy to mapped and translated destinations and retain explicit outer IPv6 restrictions. Reject IPv6 zone IDs and ambiguous literals.

Ignore proxy environment settings. After a failed pre-request TCP connection attempt, try only another previously approved address from the same lookup within the total deadline. Rebuild headers on origin changes, stripping authorization, cookies and other secrets. Reject HTTPS-to-HTTP redirects. Enforce maxResponseBytes on incrementally decoded bytes. See DESIGN.md for error codes, encoding support and acceptance gates.

Reject any own `headers` property, including an empty object or an explicit `undefined`, with INVALID_POLICY before DNS or dialing. Type the option as `headers?: never`. The error names the option and omits all supplied values. Reject undocumented options and unsupported methods before I/O. TLS chain and identity checks are mandatory.

A cut off, reset or mis-framed message is RESPONSE_PROTOCOL; a bad content coding inside intact framing is RESPONSE_ENCODING; a final status outside 200-599, or 101, is RESPONSE_PROTOCOL. The full precedence is in [ADR 0011](../decisions/0011-parity-tightening-after-review.md).

Generate exactly five headers per hop: Host from the current authority (port only when nondefault), User-Agent safe-fetch-guard/<package version>, Accept */*, Accept-Encoding gzip, deflate, br, and Connection close. Never send Authorization, Cookie or Proxy-Authorization. Count every followed redirect including same-origin hops. Default and hard maximum are three; callers may choose integers from zero to three. Accept identity, gzip, deflate and br individually; bound decoded bytes. The Python transport omits br from Accept-Encoding and rejects Brotli responses because the standard library has no Brotli decoder; shared fixtures match in decision and error code. Other differences are recorded in ADRs 0009, 0011 and 0012 and in the Python README.

A `SafeFetchError` leaving a public entry point carries only its code and fixed message. In Python it is raised afresh, with no cause, context or internal frame, because those can hold peer addresses, DNS answers or response bytes.

Python propagates other `BaseException` instances unchanged. Before they leave a public entry point, the package clears its local variables from package traceback frames, including frames in chained causes and contexts.
