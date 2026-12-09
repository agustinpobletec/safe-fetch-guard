# safe-fetch-guard for Python

Version 0.1.0 is under development and unpublished. The intended distribution
name is safe-fetch-guard. Install a verified locally built wheel with
`python -m pip install --no-deps path/to/safe_fetch_guard-0.1.0-py3-none-any.whl`.
The core requires CPython 3.11 or later and uses the standard library.

## Intended interface

```python
from safe_fetch_guard import validate_url

destination = validate_url("https://example.org/")
```

The reference contract is [ADR 0009](https://github.com/agustinpobletec/safe-fetch-guard/blob/phase-6-python-port/docs/decisions/0009-python-core-and-parity.md).
The port is synchronous. It does not include requests or httpx adapters.
The Python transport supports gzip and deflate and omits Brotli.

| Request option | Default | Meaning |
| --- | --- | --- |
| method | GET | GET or HEAD |
| policy | Empty policy | Apply default destination policy |
| max_redirects | 3 | Allow zero to three redirects |
| timeout_ms | 5000 | Total deadline in milliseconds |
| max_response_bytes | 1048576 | Maximum decoded bytes |
| signal | Omitted | Optional cancellation event |

Supplying headers or an unknown option raises INVALID_POLICY. The default
mixed DNS policy is reject. IP literals and DNS answers use the
[range policy](https://github.com/agustinpobletec/safe-fetch-guard/blob/phase-6-python-port/packages/py/src/safe_fetch_guard/_ip.py).
See the [implementation checkpoint](https://github.com/agustinpobletec/safe-fetch-guard/blob/phase-6-python-port/docs/ai/STATE.md)
for tested behavior and open verification work. URL validation alone cannot
constrain a later request made with a different client. Applications remain
responsible for remote content, authorization, and network egress policy.
