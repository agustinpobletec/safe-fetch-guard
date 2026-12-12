from collections.abc import Callable
from functools import wraps
import sys
import traceback
from typing import Literal, ParamSpec, TypeVar

ErrorCode = Literal[
    "INVALID_POLICY",
    "INVALID_URL",
    "CREDENTIALS",
    "SCHEME",
    "PORT",
    "HOST",
    "ADDRESS",
    "DNS",
    "CONNECTION",
    "TLS",
    "REDIRECT",
    "REDIRECT_LIMIT",
    "TIMEOUT",
    "ABORTED",
    "RESPONSE_LIMIT",
    "RESPONSE_ENCODING",
    "RESPONSE_PROTOCOL",
]

MESSAGES = {
    "INVALID_POLICY": "Invalid request policy.",
    "INVALID_URL": "Invalid URL.",
    "CREDENTIALS": "URL credentials are forbidden.",
    "SCHEME": "Scheme is not permitted.",
    "PORT": "Port is not permitted.",
    "HOST": "Host is not permitted.",
    "ADDRESS": "Destination address is not permitted.",
    "DNS": "Name resolution failed.",
    "CONNECTION": "Connection failed.",
    "TLS": "TLS authentication failed.",
    "REDIRECT": "Invalid redirect.",
    "REDIRECT_LIMIT": "Redirect limit reached.",
    "TIMEOUT": "Request deadline expired.",
    "ABORTED": "Request was cancelled.",
    "RESPONSE_LIMIT": "Response exceeds the byte limit.",
    "RESPONSE_ENCODING": "Invalid response encoding.",
    "RESPONSE_PROTOCOL": "Invalid HTTP response.",
}


class SafeFetchError(Exception):
    def __init__(self, code: ErrorCode, option: Literal["headers"] | None = None) -> None:
        self.code = code
        self._option = option
        message = "The headers option is not supported." if option == "headers" else MESSAGES[code]
        super().__init__(message)

    def __reduce__(self) -> tuple[type["SafeFetchError"], tuple[ErrorCode, Literal["headers"] | None]]:
        # The default reduction would pass the message where the code is expected.
        return type(self), (self.code, self._option)


_P = ParamSpec("_P")
_R = TypeVar("_R")


def _clear_package_frames(error: BaseException, active_frame: object) -> None:
    """Clear package locals from an exception that must keep its original type."""
    pending: list[BaseException | None] = [error]
    seen: set[int] = set()
    while pending:
        current = pending.pop()
        if current is None or id(current) in seen:
            continue
        seen.add(id(current))
        for frame, _ in traceback.walk_tb(current.__traceback__):
            if (frame is active_frame
                    or frame.f_globals.get("__name__", "").split(".")[0] != "safe_fetch_guard"):
                continue
            try:
                frame.clear()
            except RuntimeError:
                # An outer redacted boundary will revisit active caller frames.
                pass
        pending.extend((current.__cause__, current.__context__))


def redacted(function: Callable[_P, _R]) -> Callable[_P, _R]:
    """Raise a fresh error from a public entry point, carrying only its code.

    The original keeps causes, contexts and frames whose locals can hold the
    peer address, DNS answers or response bytes.
    """
    @wraps(function)
    def wrapper(*args: _P.args, **kwargs: _P.kwargs) -> _R:
        active_frame = sys._getframe()
        try:
            return function(*args, **kwargs)
        except SafeFetchError as error:
            code, option = error.code, error._option
        except BaseException as error:
            _clear_package_frames(error, active_frame)
            raise
        finally:
            # A traceback keeps this frame, so it must not hold the caller's input.
            del args, kwargs
        raise SafeFetchError(code, option)

    return wrapper
