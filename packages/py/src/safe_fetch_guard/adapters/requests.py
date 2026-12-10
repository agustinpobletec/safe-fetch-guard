"""Return a native requests.Response from the guarded Python transport."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .._fetch import safe_fetch
from .._options import snapshot_options
from .._url import validate_url

if TYPE_CHECKING:
    import requests


def safe_fetch_requests(url: str, **options: object) -> requests.Response:
    """Fetch through safe_fetch and adapt the result without client networking.

    The caller-installed requests package only builds the response object. It
    cannot add proxies, cookies, automatic redirects, retries or headers.
    """
    import requests

    config = snapshot_options(options)
    guarded = safe_fetch(url, **options)
    result = requests.Response()
    result.status_code = guarded.status
    result.reason = guarded.reason
    result.headers = requests.structures.CaseInsensitiveDict(guarded.headers)
    result._content = b"" if guarded.body is None else guarded.body
    result._content_consumed = True
    result.url = guarded.url or validate_url(url).href
    result.encoding = requests.utils.get_encoding_from_headers(result.headers)
    result.request = requests.Request(config.method, result.url).prepare()
    return result
