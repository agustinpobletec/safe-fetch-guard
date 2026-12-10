"""Return a native requests.Response from the guarded Python transport."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .._errors import SafeFetchError, redacted
from .._fetch import safe_fetch
from .._options import snapshot_options
from .._url import validate_url

if TYPE_CHECKING:
    import requests


@redacted
def safe_fetch_requests(url: str, **options: object) -> requests.Response:
    """Fetch through safe_fetch and adapt the result without client networking.

    The caller-installed requests package only builds the response object. It
    cannot add proxies, cookies, automatic redirects, retries or headers.
    """
    try:
        import requests
    except BaseException:
        # This frame stays on the traceback, so it must not hold the caller's input.
        url, options = "", {}
        raise

    config = snapshot_options(options)
    guarded = safe_fetch(url, **options)
    try:
        result = requests.Response()
        result.status_code = guarded.status
        result.reason = guarded.reason
        headers: requests.structures.CaseInsensitiveDict[str] = (
            requests.structures.CaseInsensitiveDict())
        for name, value in guarded.headers:
            headers[name] = f"{headers[name]}, {value}" if name in headers else value
        result.headers = headers
        result._content = b"" if guarded.body is None else guarded.body
        result._content_consumed = True
        result.url = guarded.url or validate_url(url).href
        result.encoding = requests.utils.get_encoding_from_headers(result.headers)
        result.request = requests.Request(config.method, result.url).prepare()
    except Exception:
        pass
    else:
        return result
    # Native exceptions can carry peer-controlled text, so none is chained.
    raise SafeFetchError("RESPONSE_PROTOCOL")
