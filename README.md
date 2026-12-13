# safe-fetch-guard

Safe Fetch Guard helps Node.js and Python services reduce server-side request forgery (SSRF) risk when fetching user-supplied URLs. It checks destinations, pins approved IP addresses, revalidates redirects and limits response time and size.

## Install and try 0.1.0 in under 10 minutes

Choose either runtime or compare both. Start each block in its own empty folder. You need internet access to install the package. The demo itself makes no DNS lookups or HTTP requests. No clone, API key or running server is needed.

### Node.js · npm

Use Node.js 22, 24 or 26 with npm. Paste the whole block into PowerShell or Bash. This uses the same validation step as the [Express example](docs/examples/src/express.mjs).

```sh
npm init -y
npm install @agustinpobletec/safe-fetch-guard@0.1.0
node --input-type=module -e "
import { validateUrl, SafeFetchError } from '@agustinpobletec/safe-fetch-guard';
console.log('OK', validateUrl('https://example.org/').href);
try {
  validateUrl('https://127.0.0.1/');
  throw new Error('Expected loopback rejection');
} catch (err) {
  if (!(err instanceof SafeFetchError)) throw err;
  console.log('BLOCKED', err.code);
}"
```

### Python · PyPI

Use CPython 3.11+ with pip and venv. This adapts the [Python example](packages/py/README.md) and runs inside a new virtual environment without activation. The commands below use PowerShell on Windows. On macOS or Linux, use `python3` for the first command and replace both instances of `.venv/Scripts/python` with `.venv/bin/python`.

```sh
python -m venv .venv
.venv/Scripts/python -m pip install safe-fetch-guard==0.1.0
.venv/Scripts/python -c "
from safe_fetch_guard import validate_url, SafeFetchError
print('OK', validate_url('https://example.org/').href)
try:
    validate_url('https://127.0.0.1/')
except SafeFetchError as err:
    print('BLOCKED', err.code)
else:
    raise RuntimeError('Expected loopback rejection')
"
```

### Expected output for both

Look for these two lines after the installation messages:

```text
OK https://example.org/
BLOCKED ADDRESS
```

The example URL passes the local policy. The second URL points back to the machine running the code, so the validator raises `SafeFetchError` with code `ADDRESS`. A hostname that passes this check can still resolve to a restricted address. Use `safeFetch` or `safe_fetch` for the actual request so DNS answers and redirects are checked too.

[Short video script and three feedback questions](docs/community/DEMO.md)

## Making a request in Node.js

This short example illustrates the API; CI does not execute it because it would make an outbound request. For framework examples, see the [integration guide](docs/INTEGRATIONS.md).

```js executable
import { SafeFetchError, safeFetch, validateUrl } from "@agustinpobletec/safe-fetch-guard";
const input = "https://example.com/";
try {
  validateUrl(input);
  const response = await safeFetch(input);
  console.log(response.status);
} catch (error) {
  if (error instanceof SafeFetchError) console.error(error.code);
  else throw error;
}
```

`validateUrl` is synchronous and performs no DNS or network I/O. It validates URL syntax, policy and IP literals. For DNS destinations and redirects, use `safeFetch`, which repeats validation and applies the transport controls. See the [API design](DESIGN.md#public-contract) and [integration examples](docs/examples/README.md).

## Options and defaults

| Option | Default | Description |
| --- | ---: | --- |
| `method` | `GET` | `GET` or `HEAD` only. Request bodies are unsupported. |
| `maxRedirects` | 3 | Integer from 0 to 3; counts followed redirects. |
| `timeoutMs` | 5,000 | Total deadline in milliseconds, including DNS and response reading; range 1–120,000. |
| `maxResponseBytes` | 1,048,576 | Maximum decoded response bytes (1 MiB); range 1–67,108,864. |
| `signal` | none | Optional `AbortSignal`. |
| `headers` | unsupported | Any own `headers` key, including one set to `undefined`, causes `INVALID_POLICY`. |
| `policy` | default URL policy | Pass a `UrlPolicy` object here. |

### URL policy

Pass these keys inside `safeFetch(url, { policy: { … } })` or directly as the second argument to `validateUrl`.

| Option | Default | Description |
| --- | ---: | --- |
| `allowedSchemes` | `http`, `https` | Explicit schemes replace the default set. |
| `allowedPorts` | HTTP 80; HTTPS 443 | Per-scheme lists replace that scheme's default ports. |
| `allowlist` | none | Optional exact canonical host and CIDR restrictions. |
| `denylist` | none | Optional exact host and CIDR denials; built-in address denials always apply. |
| `mixedDnsAnswers` | `reject` | `filter` is an explicit opt-in to discard denied DNS answers. |
| `nat64Prefixes` | none | Optional operator-configured RFC 6052 translation prefixes. |

These defaults and accepted ranges are defined in [`options.ts`](packages/ts/src/options.ts) and [`policy.ts`](packages/ts/src/policy.ts); their regression tests are in [`options.test.mjs`](packages/ts/test/options.test.mjs) and [`validate-url.test.mjs`](packages/ts/test/validate-url.test.mjs).

## Errors

`SafeFetchError` exposes a stable `code`. Messages are fixed and omit raw URLs, DNS answers, IP addresses, causes, headers, paths and query strings; callers should make decisions using `code`, not message text.

| Code | When it occurs |
| --- | --- |
| `INVALID_POLICY` | An unsupported option or malformed policy is supplied. |
| `INVALID_URL` | URL syntax is invalid or incomplete. |
| `CREDENTIALS` | The URL contains user information. |
| `SCHEME` | The scheme is unsupported or disallowed by policy. |
| `PORT` | The effective port is not allowed. |
| `HOST` | The host is malformed, denied by host rules, or not permitted by an allowlist. |
| `ADDRESS` | A literal or DNS destination is blocked by address policy. |
| `DNS` | Resolution fails or returns invalid/empty answers. |
| `CONNECTION` | All approved connection attempts fail or a transport error occurs. |
| `TLS` | TLS identity or trust verification fails. |
| `REDIRECT` | The redirect header is invalid or the hop attempts an HTTPS-to-HTTP downgrade. A rejected destination can instead return a URL or policy error. |
| `REDIRECT_LIMIT` | The configured redirect limit is reached. |
| `TIMEOUT` | The total request deadline expires. |
| `ABORTED` | The caller's signal cancels the request. |
| `RESPONSE_LIMIT` | Decoded response bytes exceed the configured maximum. |
| `RESPONSE_ENCODING` | The response uses an unsupported or invalid content encoding. |
| `RESPONSE_PROTOCOL` | The HTTP response is malformed, truncated or incomplete. |

The public codes and fixed messages are defined in [`errors.ts`](packages/ts/src/errors.ts).

## Tested security behavior

The links below identify regression evidence for the stated behavior. They cover controlled offline cases; they are not a claim that every operating system, network path, resolver, or application deployment is secure.

| Behavior exercised | Evidence |
| --- | --- |
| URL and numeric-address normalization, special-address policy, and rejection before I/O | [`validate-url.test.mjs`](packages/ts/test/validate-url.test.mjs), [`ip.test.mjs`](packages/ts/test/ip.test.mjs), [ADR 0002](docs/decisions/0002-network-policy-and-limits.md) |
| DNS answer validation and use of approved peers, including mixed-answer policy | [`resolver.test.mjs`](packages/ts/test/resolver.test.mjs), [`fetch.test.mjs`](packages/ts/test/fetch.test.mjs), [ADR 0002](docs/decisions/0002-network-policy-and-limits.md) |
| TLS hostname, SNI, and certificate-trust checks on local test servers | [`transport.test.mjs`](packages/ts/test/transport.test.mjs) |
| Redirect revalidation, HTTPS downgrade rejection, and no credentials on outbound hops | [`fetch.test.mjs`](packages/ts/test/fetch.test.mjs), [`transport.test.mjs`](packages/ts/test/transport.test.mjs), [ADR 0003](docs/decisions/0003-phase-two-request-options.md) |
| Decoded response-size bounds, response deadlines, and header handling | [`transport.test.mjs`](packages/ts/test/transport.test.mjs), [`fetch.test.mjs`](packages/ts/test/fetch.test.mjs), [ADR 0005](docs/decisions/0005-response-content-length.md) |
| Rejection of caller headers, unsupported methods and malformed options before I/O | [`options.test.mjs`](packages/ts/test/options.test.mjs), [`fetch.test.mjs`](packages/ts/test/fetch.test.mjs), [ADR 0003](docs/decisions/0003-phase-two-request-options.md) |
| Redacted public errors for resolver and request failures | [`fetch.test.mjs`](packages/ts/test/fetch.test.mjs), [`errors.ts`](packages/ts/src/errors.ts) |

## Boundaries and limitations

- This is not a WAF, an inbound-request filter, an application authorization system, or a general-purpose proxy. It only governs requests made through `safeFetch`.
- Version 0.1.0 supports `GET` and `HEAD`; it does not support `POST`, request bodies, or caller-provided headers. These inputs are not silently forwarded.
- The client connects directly and ignores proxy environment variables. Transparent proxies, network address translation, service meshes, and egress routing can alter the effective path. See the [transport tests](packages/ts/test/transport.test.mjs).
- The built-in NAT64 rule covers the well-known prefix. Operators must configure their own supported RFC 6052 prefix layouts; unknown DNS64/NAT64 or private translation paths require network-specific controls. See [ADR 0002](docs/decisions/0002-network-policy-and-limits.md).
- It cannot make a public relay safe, limit total application concurrency or aggregate memory, validate fetched content, or replace outbound firewall/egress policy. See the [security model](docs/SECURITY_MODEL.md) and [full design limits](docs/ai/THREAT_MODEL.md#residual-risks-and-exclusions).

## Integrations

Express, Fastify, and Next.js route-handler examples live in [`docs/examples/`](docs/examples/README.md). CI syntax-checks these modules without installing or running the frameworks. Read the [integration guide](docs/INTEGRATIONS.md).

## When to use this library

Use it when an application must fetch a user-controlled URL and needs a small Node.js API that owns URL checks, per-hop destination validation, connection pinning, and response bounds. It is not a substitute for application-specific authorization, rate/concurrency limits, content validation, or network egress controls.

## Project status

This is a pre-1.0 project, so public APIs and policy defaults may change. The TypeScript package is the reference implementation. The [Python parity package](packages/py/README.md) targets CPython 3.11+ with optional `requests` and `httpx` adapters. Its README lists known differences from the reference.

- [FAQ](docs/FAQ.md)
- [Security model](docs/SECURITY_MODEL.md)
- [Security reporting policy](SECURITY.md)
- [Changelog](CHANGELOG.md)
- [Contributing](CONTRIBUTING.md)
