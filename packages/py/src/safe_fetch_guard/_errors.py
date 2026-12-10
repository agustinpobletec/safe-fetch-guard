from typing import Literal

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
