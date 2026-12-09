"""Validate request controls before network operations."""

from dataclasses import dataclass
from threading import Event
from typing import Literal, cast

from ._errors import SafeFetchError


@dataclass(frozen=True)
class RequestConfiguration:
    method: Literal["GET", "HEAD"]
    signal: Event | None
    policy: dict[str, object]
    max_redirects: int
    timeout_ms: int
    max_response_bytes: int


OPTION_NAMES = frozenset(
    {"method", "signal", "policy", "max_redirects", "timeout_ms", "max_response_bytes", "headers"}
)


def _integer(value: object, minimum: int, maximum: int) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise SafeFetchError("INVALID_POLICY")
    return value


def _policy(value: object, *, nested: bool = False) -> dict[str, object]:
    if type(value) is not dict:
        raise SafeFetchError("INVALID_POLICY")
    snapshot: dict[str, object] = {}
    for key, item in value.items():
        if type(key) is not str:
            raise SafeFetchError("INVALID_POLICY")
        if type(item) is dict and not nested:
            snapshot[key] = _policy(item, nested=True)
        elif type(item) in (list, tuple):
            if any(type(element) not in (str, int) for element in item):
                raise SafeFetchError("INVALID_POLICY")
            snapshot[key] = list(item)
        elif type(item) in (str, bool, int):
            snapshot[key] = item
        else:
            raise SafeFetchError("INVALID_POLICY")
    return snapshot


def snapshot_options(options: object) -> RequestConfiguration:
    if type(options) is not dict or any(type(key) is not str for key in options):
        raise SafeFetchError("INVALID_POLICY")
    if "headers" in options:
        raise SafeFetchError("INVALID_POLICY", "headers")
    if not OPTION_NAMES.issuperset(options):
        raise SafeFetchError("INVALID_POLICY")
    method = options.get("method", "GET")
    if type(method) is not str or method not in ("GET", "HEAD"):
        raise SafeFetchError("INVALID_POLICY")
    signal = options.get("signal")
    if "signal" in options and type(signal) is not Event:
        raise SafeFetchError("INVALID_POLICY")
    return RequestConfiguration(
        method=cast(Literal["GET", "HEAD"], method),
        signal=signal,
        policy=_policy(options.get("policy", {})),
        max_redirects=_integer(options.get("max_redirects", 3), 0, 3),
        timeout_ms=_integer(options.get("timeout_ms", 5000), 1, 120000),
        max_response_bytes=_integer(options.get("max_response_bytes", 1048576), 1, 67108864),
    )
