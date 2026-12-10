# safe-fetch-guard for Python

Version 0.1.0 is under development and unpublished. The distribution name is
`safe-fetch-guard`. Install a verified locally built wheel with
`python -m pip install --no-deps path/to/safe_fetch_guard-0.1.0-py3-none-any.whl`.
The core requires CPython 3.11 or later and uses only the standard library.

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
This is the only approved wire-level difference from the TypeScript transport;
fixture decisions and error codes match.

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

Supplying headers or an unknown option raises `INVALID_POLICY`. The default
mixed DNS policy is reject. IP literals and DNS answers use the range policy in
[`_ip.py`](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/packages/py/src/safe_fetch_guard/_ip.py).
URL validation alone cannot constrain a later request made with a different
client. Applications remain responsible for remote content, authorization, and
network egress policy.

See the [project state](https://github.com/agustinpobletec/safe-fetch-guard/blob/main/docs/ai/STATE.md)
for tested versions, coverage and open verification work.
