"""Return a native httpx.Response from the guarded Python transport."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .._fetch import safe_fetch
from .._options import snapshot_options
from .._url import validate_url

if TYPE_CHECKING:
    import httpx


def safe_fetch_httpx(url: str, **options: object) -> httpx.Response:
    """Fetch through safe_fetch and adapt the result without client networking.

    The caller-installed httpx package only builds the response object. It
    cannot add proxies, cookies, automatic redirects, retries or headers.
    """
    import httpx

    config = snapshot_options(options)
    guarded = safe_fetch(url, **options)
    request = httpx.Request(config.method, guarded.url or validate_url(url).href)
    return httpx.Response(
        guarded.status,
        headers=list(guarded.headers),
        content=b"" if guarded.body is None else guarded.body,
        request=request,
    )
