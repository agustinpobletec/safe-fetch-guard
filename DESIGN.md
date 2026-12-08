# safe-fetch-guard v1 design

Proposed for owner approval on 2026-12-08. Apache-2.0. The requirements below are implementation and release gates. They have not been demonstrated by a shipping package.

## Users and trust boundary

A link-preview or import service receives an untrusted URL. The submitter can control its spelling, DNS answers, every redirect and all response bytes. Protect internal services, cloud credentials, service availability and confidential diagnostics. Trust the caller's policy, OS resolver, certificate store, kernel and egress routing. Each request must use a numeric destination approved for that specific hop. Pure validation alone cannot authorize a later request through another client.

## Public contract

```ts
type Scheme = "http" | "https"
type Rules = { hosts?: readonly string[], cidrs?: readonly string[] }
type UrlPolicy = {
  allowedSchemes?: readonly Scheme[]
  allowedPorts?: Partial<Record<Scheme, readonly number[]>>
  allowlist?: Rules
  denylist?: Rules
}
type ValidatedUrl = Readonly<{
  href: string, scheme: Scheme, hostname: string, port: number,
  hostKind: "dns" | "ipv4" | "ipv6"
}>
type SafeFetchOptions = {
  policy?: UrlPolicy, method?: "GET" | "HEAD", maxRedirects?: number,
  timeoutMs?: number, maxResponseBytes?: number, signal?: AbortSignal
}
declare function validateUrl(input: string, policy?: UrlPolicy): ValidatedUrl
declare function safeFetch(input: string, options?: SafeFetchOptions): Promise<Response>
```

Accept a raw string so checks can see syntax that a previously constructed URL might discard. Return immutable canonical components. Hostname omits IPv6 brackets, port is effective, and href excludes fragments. Both operations reject invalid policy. safeFetch snapshots options before its first await and always repeats validation. GET is the default. Return a bounded, fully buffered standard Response with final status and sanitized end-to-end headers. HEAD and bodyless statuses have a null body. A constructed Response has no transport URL or redirect history. Ordinary final 4xx/5xx responses resolve. No request body, caller headers, cookies or ambient credentials.

| Setting | Default and semantics |
| --- | --- |
| Scheme and port | HTTP on 80, HTTPS on 443. An explicitly supplied list replaces its dimension. Missing scheme keys keep defaults. Empty sets admit nothing. Ports must be integers from 1 to 65535. |
| Policy | Built-in denials always win. Host rules match exact canonical names or canonical literals, without suffix matching. CIDR rules use canonical network addresses and prefix lengths. Reject malformed rules. Each supplied allowlist dimension restricts independently, and every DNS answer must pass the address dimension. A matching deny rule in either dimension rejects the hop. |
| Redirects | Three hops. Zero rejects the first redirect requiring traversal. Reject HTTPS to HTTP downgrade. |
| Time and size | 5,000 ms total and 1,048,576 body bytes. Accept positive safe integers up to 120,000 ms and 64 MiB, respectively. Accept integer redirect limits from 0 to 10. These are product defaults, pending workload measurements. |
| Errors | SafeFetchError extends Error with stable code: INVALID_POLICY, INVALID_URL, CREDENTIALS, SCHEME, PORT, HOST, ADDRESS, DNS, CONNECTION, TLS, REDIRECT, REDIRECT_LIMIT, TIMEOUT, ABORTED, RESPONSE_LIMIT, RESPONSE_ENCODING or RESPONSE_PROTOCOL. Public diagnostics use fixed messages and omit raw causes, inputs, headers, addresses, paths and query strings. |

## Parse and classify before I/O

Use the WHATWG URL parser for URL structure and relative reference resolution. Implement the security-sensitive numeric parser and prefix matching in the library. A small raw-authority gate rejects control characters, whitespace, backslashes, userinfo (including empty userinfo), percent escapes in authority, zone identifiers, missing authority, empty ports and malformed brackets. Reject ambiguous numeric hosts on parse failure instead of retrying them as DNS names. For parity, accept ASCII DNS names only, validate label syntax and lengths, lowercase and remove one final dot. Reject single-label names and localhost or its subdomains. Accept ASCII internationalized labels subject to parser consistency. Preserve the original reference long enough to apply the same lexical checks to redirect authorities before URL resolution can erase them. [URL Standard, host and IPv4 parsers](https://url.spec.whatwg.org/)

Parse decimal, octal, hexadecimal and abbreviated IPv4 forms to four bytes with overflow checks. Parse IPv6 to sixteen bytes. Require agreement between numeric interpretation and the URL parser. For v1 reject the entire IPv4-mapped IPv6 prefix, including public embeddings, consistently in literals and DNS results. Normalize OS-reported mapped peer addresses only for comparison with an already approved native IPv4 dial. Conservatively reject known NAT64 prefixes in full, including the well-known /96 and local-use /48. Reject other IPv6 transition ranges and addresses outside ordinary global unicast. Deny all IANA special-purpose allocations by default, including globally reachable special exceptions, plus multicast, reserved and unallocated address classes as defined by the release's versioned prefix table. Include a documented provider-specific deny entry for Azure's platform virtual IP. Record provenance and boundary tests per table entry. Operators must deny their own translation prefixes and environment-specific service routes. [IPv4 registry](https://www.iana.org/assignments/iana-ipv4-special-registry/) · [IPv6 registry](https://www.iana.org/assignments/iana-ipv6-special-registry/) · [RFC 6052](https://www.rfc-editor.org/rfc/rfc6052) · [Azure platform IP](https://learn.microsoft.com/en-us/azure/virtual-network/what-is-ip-address-168-63-129-16)

## Connect and read

1. For a literal, skip DNS. For a hostname, perform one OS lookup with all families per hop using the absolute DNS name. Reject an empty set, invalid answer, any denied address or resolution failure. One lookup means one application-level snapshot, irrespective of DNS packets or OS caching. Choose the first approved answer in returned order. No retries or family fallback. An expired or cancelled lookup cannot schedule a connection even if the OS completes it later. [Node DNS](https://nodejs.org/api/dns.html)
2. Use node:http or node:https with a fresh direct transport for each hop, numeric destination, no environment proxy and no socket reuse. Generate Host from the URL authority including brackets and any nondefault port. For HTTPS DNS names, send the original canonical name in SNI and verify the certificate against that name using normal trust-chain checks. For IP literals, omit SNI and verify the IP subject alternative name. Test the selected peer, Host and certificate independently. The connector fails closed when it cannot enforce the identity contract. [Node HTTP](https://nodejs.org/api/http.html) · [Node TLS](https://nodejs.org/api/tls.html)
3. Follow only 301, 302, 303, 307 and 308 with a single valid Location. Reject missing, duplicate or malformed Location for those statuses. Preserve GET or HEAD, close the old response immediately, revalidate the new reference, resolve again and create a new connection. Send only library-generated headers on each hop. Disable automatic redirect handling.
4. Use a monotonic deadline from call entry through final body completion. Set a finite response-header limit of 16 KiB per hop. Request identity content encoding and reject other encodings. Count entity body octets after transfer framing. Check declared length early, count actual bytes even without Content-Length, and reject truncated responses. Destroy resources on error, cancellation or timeout. Strip hop-by-hop headers and their Connection-nominated fields before constructing the Response. Application-wide concurrency, aggregate memory budgets and safe processing of response content remain the caller's responsibility.

## Compatibility targets and release gates

| Target on 2026-12-08 | Required evidence before advertising compatibility |
| --- | --- |
| Node 22, 24 (maintenance LTS), 26 (active LTS) | CI per major, ESM and CJS consumer imports, declarations, controlled HTTP/TLS integration and identical policy decisions. Use currently patched releases. |
| CPython 3.11 through 3.15 | Phase 6 standalone standard-library transport and shared fixture suite on each minor. Test caller-installed requests and httpx at explicitly recorded compatible versions. |
| CPython 3.10 | Requested compatibility floor. Run core/parity gates separately and label upstream EOL since 2026-10-01. Adapter availability depends on compatible upstream versions. |

Refresh this matrix at release. Repository maintenance scripts may require Python 3.11 independently of package compatibility. [Node release schedule](https://github.com/nodejs/Release#release-schedule) · [Python version status](https://devguide.python.org/versions/)

The Python port exposes validate_url and safe_fetch with matching decisions and error codes. Adapters must route through the guarded transport or prove equivalent per-hop pinning, certificate identity and bounds. They must disable environment proxies, cookies, automatic redirects and retries. Qualify each adapter/version separately. Browser and edge runtimes, proxies, streaming uploads, authenticated webhooks and arbitrary third-party client configuration are outside v1. Public relays, compromised trusted infrastructure and private services on otherwise public routes require deployment-specific egress controls.

## Acceptance criteria

Use deterministic fixtures and controlled TLS peers. Assert zero network calls on static rejection, zero dial attempts on mixed answers, one lookup per DNS hop, numeric peer equality, correct Host and SNI, certificate mismatch rejection, independent redirect validation, exact byte boundaries, deadline/cancellation during each stage and no late dial. Check redaction including error serialization. Require at least 95% each for lines, branches, functions and statements in TS production code and 95% line and branch coverage in Python. Verify cross-language decisions by fixture ID. Design review cannot establish transport safety or coverage.

See [alternative comparison](docs/research/2026-12-08-ssrf-packages.md) and [decision record](docs/decisions/0001-v1-request-boundary.md).
