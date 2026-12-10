# safe-fetch-guard for Python

Version 0.1.0 is under development and unpublished. The distribution name is
`safe-fetch-guard`. The core requires CPython 3.11 or later and uses only the
standard library. Install a verified locally built wheel:

```sh
python -m pip install --no-deps path/to/safe_fetch_guard-0.1.0-py3-none-any.whl
```

The optional adapters need their client library. Leave `--no-deps` off so pip
can install it, and quote the argument:

```sh
python -m pip install "path/to/safe_fetch_guard-0.1.0-py3-none-any.whl[requests]"
python -m pip install "path/to/safe_fetch_guard-0.1.0-py3-none-any.whl[httpx]"
```

## Interface

```python
from safe_fetch_guard import SafeFetchError, safe_fetch, validate_url

destination = validate_url("https://example.org/")
response = safe_fetch(destination.href, timeout_ms=5000)
status, body, final_url = response.status, response.body, response.url
```

The reference contract is [ADR 0009](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/docs/decisions/0009-python-core-and-parity.md).
The port is synchronous and buffers the response. The Python transport supports
identity, gzip and zlib-wrapped deflate, omits `br` from `Accept-Encoding` and
rejects Brotli responses because the standard library has no Brotli decoder.
Shared fixtures produce the same decisions and error codes; they use the default
policy and an injected transport, so they do not compare wire behaviour.
Outside them the packages differ; see [known differences](#known-differences).

## Optional requests and httpx adapters

Adapters return the client library's native response object while keeping all
networking in the guarded core transport. Install an extra and import the
matching adapter:

```python
from safe_fetch_guard.adapters.requests import safe_fetch_requests

response = safe_fetch_requests("https://example.org/", timeout_ms=5000)
print(response.status_code, response.text)
```

```python
from safe_fetch_guard.adapters.httpx import safe_fetch_httpx

response = safe_fetch_httpx("https://example.org/", timeout_ms=5000)
print(response.status_code, response.text)
```

The adapters do not use the client's networking stack, so caller session
proxies, cookies, authentication headers, automatic redirects and retries do not
apply. Redirects, DNS pinning, headers, TLS identity and bounds remain under the
core contract. The clients are optional development and runtime extras, not
required dependencies of the core package.

## Request options

| Request option | Default | Meaning |
| --- | --- | --- |
| method | GET | GET or HEAD |
| policy | Empty policy | Apply default destination policy |
| max_redirects | 3 | Allow zero to three redirects |
| timeout_ms | 5000 | Total deadline in milliseconds |
| max_response_bytes | 1048576 | Maximum decoded bytes |
| signal | Omitted | Optional `threading.Event` cancellation |

Supplying headers or an unknown option raises `INVALID_POLICY`. Omit `signal`
when you have no event: passing `signal=None` also raises `INVALID_POLICY`.

## Policy

`policy` is a `dict` accepted by `safe_fetch` and as the second argument of
`validate_url`. Unknown keys raise `INVALID_POLICY`.

| Policy key | Default | Meaning |
| --- | --- | --- |
| allowed_schemes | `["http", "https"]` | Schemes that may be used |
| allowed_ports | `{"http": [80], "https": [443]}` | Ports per scheme; a supplied list replaces that scheme's default |
| allowlist | Empty | `{"hosts": [...], "cidrs": [...]}`; each supplied list restricts |
| denylist | Empty | Same shape; a match rejects |
| mixed_dns_answers | `"reject"` | `"filter"` keeps only the permitted DNS answers |
| nat64_prefixes | `[]` | Operator-specific RFC 6052 translation prefixes |

Host rules match exact names or address literals, without suffix matching.
Built-in address denials always apply.

## Errors

Request, URL and option failures raise `SafeFetchError` with a stable `code` and
a fixed message, with no cause, context or input. A call with missing or extra
positional arguments raises `TypeError`. Calling an adapter without its client
library installed raises `ModuleNotFoundError`. The package's frames in either
traceback do not hold the URL or options. This does not extend to an exception
outside the `Exception` hierarchy, such as `KeyboardInterrupt`, raised during a
fetch: its traceback can hold them.

| Code | Meaning |
| --- | --- |
| `INVALID_POLICY` | Unsupported or malformed option or policy |
| `INVALID_URL`, `CREDENTIALS`, `SCHEME`, `PORT`, `HOST` | The URL or a redirect target is rejected |
| `ADDRESS` | The destination address is not permitted |
| `DNS`, `CONNECTION`, `TLS` | Resolution, connection or certificate checks failed |
| `REDIRECT`, `REDIRECT_LIMIT` | Unusable redirect or too many redirects |
| `TIMEOUT`, `ABORTED` | The deadline expired or `signal` was set |
| `RESPONSE_LIMIT`, `RESPONSE_ENCODING`, `RESPONSE_PROTOCOL` | The response is too large, uses an unsupported coding or is malformed |

## Known differences

The TypeScript package is the reference. These differences are known; the list
may not be complete. In the first two, Python is stricter:

- Internationalized (`xn--`) labels are accepted only when they decode to digits,
  hyphens, `a` to `z` and the accented letters U+00E0 to U+00FF (except U+00F7).
  Other labels, including `ß`, raise `HOST`
  ([ADR 0012](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/docs/decisions/0012-python-rejects-unverified-idn-labels.md)).
- Bytes that have already arrived after a complete response, a bare line feed
  before the status line, an empty chunk extension name, and response
  heads whose raw size, interim responses and blank lines included, exceeds
  16 KiB raise `RESPONSE_PROTOCOL`.

Other differences:

- Brotli raises `RESPONSE_ENCODING`, also on `HEAD`, 204, 304 and empty 205
  responses, which TypeScript returns. So does a `Content-Encoding` value padded
  with a non-breaking space.
- Certificate trust comes from Python's default TLS context, which honours
  `SSL_CERT_FILE`, `SSL_CERT_DIR` and `SSLKEYLOGFILE`. Node uses its own settings,
  such as `NODE_EXTRA_CA_CERTS`.
- Omit an option to use its default; passing `None` raises `INVALID_POLICY`.
- On Node 22, some ASCII `xn--` labels give `INVALID_URL` where Python gives `HOST`.
- A reset right after a complete response, or a body both badly coded and
  mis-framed near the byte limit, can give a code that depends on packet timing.

## Limits to plan for

Name resolution runs in at most 16 concurrent workers per process. A lookup that
the operating system never completes keeps its slot after the request has timed
out, so slow or hostile DNS can delay other requests. Limit concurrency for
untrusted URLs in your application.

## Range policy

IP literals and DNS answers use the range policy in
[`_ip.py`](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/packages/py/src/safe_fetch_guard/_ip.py).
URL validation alone cannot constrain a later request made with a different
client. Applications remain responsible for remote content, authorization, and
network egress policy.

See the [project state](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/docs/ai/STATE.md)
for tested versions, coverage and open verification work.
