"""Synchronous fetch coordination; dependency seams are private."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import replace
from time import monotonic
from urllib.parse import urlsplit

from ._errors import SafeFetchError, redacted
from ._options import RequestConfiguration, snapshot_options
from ._resolver import Lookup, Remaining, native_lookup, resolve_peers
from ._transport import DialFailure, Response
from ._url import Policy, ValidatedUrl, compile_policy, parse_reference, validate_compiled

Request = Callable[[ValidatedUrl, str, RequestConfiguration, Remaining], Response | str]


def _redirect(location: str, base: ValidatedUrl) -> str:
    if not location or re.search(r"[\s\\\x00-\x1f\x7f\ufeff]", location):
        raise SafeFetchError("INVALID_URL")
    if re.match(r"^[a-zA-Z][a-zA-Z0-9.+-]*:", location):
        return location
    if location.startswith("//"):
        return base.scheme + ":" + location
    parts = urlsplit(base.href)
    origin = base.scheme + "://" + parts.netloc
    if location.startswith("/"):
        return origin + location
    if location.startswith("?"):
        return origin + parts.path + location
    if location.startswith("#"):
        return base.href + location
    return origin + parts.path.rpartition("/")[0] + "/" + location


@redacted
def run_fetch(
    input: str,
    options: object,
    lookup: Lookup,
    request: Request,
) -> Response:
    started = monotonic()
    config = snapshot_options(options)
    policy = compile_policy(config.policy)
    deadline = started + config.timeout_ms / 1000

    def remaining() -> float:
        if config.signal is not None and config.signal.is_set():
            raise SafeFetchError("ABORTED")
        seconds = deadline - monotonic()
        if seconds <= 0:
            raise SafeFetchError("TIMEOUT")
        return seconds

    try:
        return _follow(input, config, policy, lookup, request, remaining)
    except SafeFetchError:
        raise
    except Exception:
        pass
    # Raised outside the handler so that no unexpected detail is attached.
    remaining()
    raise SafeFetchError("CONNECTION")


def _follow(
    input: str,
    config: RequestConfiguration,
    policy: Policy,
    lookup: Lookup,
    request: Request,
    remaining: Remaining,
) -> Response:
    remaining()
    target = validate_compiled(input, policy)
    for hop in range(config.max_redirects + 1):
        remaining()
        peers = resolve_peers(target, policy, lookup, remaining)
        for peer in peers:
            remaining()
            try:
                result = request(target, peer, config, remaining)
            except SafeFetchError:
                remaining()
                raise
            except DialFailure:
                remaining()
                continue
            remaining()
            if not isinstance(result, str):
                return result if result.url else replace(result, url=target.href)
            if not result:
                raise SafeFetchError("REDIRECT")
            if hop == config.max_redirects:
                raise SafeFetchError("REDIRECT_LIMIT")
            following = _redirect(result, target)
            # The target must be well formed before the downgrade decision.
            if target.scheme == "https" and parse_reference(following).scheme == "http":
                raise SafeFetchError("REDIRECT")
            target = validate_compiled(following, policy)
            break
        else:
            raise SafeFetchError("CONNECTION")
    raise SafeFetchError("REDIRECT_LIMIT")


@redacted
def safe_fetch(input: str, **options: object) -> Response:
    from ._transport import request_peer
    return run_fetch(input, options, native_lookup, request_peer)
