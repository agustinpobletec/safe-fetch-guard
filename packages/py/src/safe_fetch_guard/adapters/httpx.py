"""Return a native httpx.Response from the guarded Python transport."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .._errors import SafeFetchError, redacted
from .._fetch import safe_fetch
from .._options import snapshot_options
from .._url import validate_url

if TYPE_CHECKING:
    import httpx


@redacted
def safe_fetch_httpx(url: str, **options: object) -> httpx.Response:
    """Fetch through safe_fetch and adapt the result without client networking.

    The caller-installed httpx package only builds the response object. It
    cannot add proxies, cookies, automatic redirects, retries or headers.
    """
    try:
        import httpx
    except BaseException:
        # This frame stays on the traceback, so it must not hold the caller's input.
        url, options = "", {}
        raise

    config = snapshot_options(options)
    try:
        httpx.URL(url)
        representable = True
    except Exception:
        representable = False
    if not representable:
        # Report the core's own code when it also rejects the URL.
        validate_url(url, config.policy)
        raise SafeFetchError("INVALID_URL")
    guarded = safe_fetch(url, **options)
    try:
        request = httpx.Request(config.method, guarded.url or validate_url(url).href)
        response = httpx.Response(
            guarded.status,
            headers=[(name.encode("latin-1"), value.encode("latin-1"))
                     for name, value in guarded.headers],
            content=b"" if guarded.body is None else guarded.body,
            request=request,
        )
    except Exception:
        pass
    else:
        return response
    # Native exceptions can carry peer-controlled text, so none is chained.
    raise SafeFetchError("RESPONSE_PROTOCOL")
