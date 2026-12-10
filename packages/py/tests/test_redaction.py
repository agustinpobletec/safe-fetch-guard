"""Public errors keep only their code: no raw cause, context or internal frames."""

import pickle
import threading
import traceback
import unittest

from http_fixture import loopback
from safe_fetch_guard import SafeFetchError, safe_fetch, validate_url
from safe_fetch_guard._fetch import run_fetch
from safe_fetch_guard._resolver import Remaining
from safe_fetch_guard._transport import DialFailure, Response, request_peer
from safe_fetch_guard._url import ValidatedUrl
from safe_fetch_guard.adapters.httpx import safe_fetch_httpx
from safe_fetch_guard.adapters.requests import safe_fetch_requests

INTERNAL = ("_transport.py", "_resolver.py", "_url.py", "_options.py", "_ip.py")


def lookup(name: str) -> list[tuple[str, int]]:
    return [("8.8.8.8", 4)]


class Redaction(unittest.TestCase):
    def assert_clean(self, error: SafeFetchError, code: str) -> None:
        self.assertEqual(error.code, code)
        self.assertIsNone(error.__cause__)
        self.assertIsNone(error.__context__)
        files = [frame.filename for frame in traceback.extract_tb(error.__traceback__)]
        self.assertEqual([name for name in files if name.endswith(INTERNAL)], [])
        self.assertNotIn("SECRET", "".join(traceback.format_exception_only(error)))
        held = [repr(value) for frame, _ in traceback.walk_tb(error.__traceback__)
                if "safe_fetch_guard" in frame.f_code.co_filename
                for value in frame.f_locals.values()]
        self.assertNotIn("SECRET", "".join(held))
        self.assertEqual(pickle.loads(pickle.dumps(error)).code, code)

    def check(self, code, call) -> None:  # type: ignore[no-untyped-def]
        # assertRaises would drop the traceback that this inspects.
        try:
            call()
        except SafeFetchError as error:
            self.assert_clean(error, code)
        else:
            self.fail("no error raised")

    def test_raw_causes_from_the_exchange_are_dropped(self) -> None:
        def raw(*args: object) -> Response:
            raise OSError("SECRET")

        def chained(*args: object) -> Response:
            try:
                raise ValueError("SECRET")
            except ValueError:
                raise SafeFetchError("TLS") from None

        def refused(*args: object) -> Response:
            raise DialFailure()

        for request, code in ((raw, "CONNECTION"), (chained, "TLS"), (refused, "CONNECTION")):
            with self.subTest(request=request.__name__):
                self.check(code, lambda: run_fetch("https://example.com/", {}, lookup, request))

    def test_cancellation_while_handling_a_raw_error(self) -> None:
        signal = threading.Event()

        def request(*args: object) -> Response:
            signal.set()
            raise OSError("SECRET")

        self.check("ABORTED", lambda: run_fetch(
            "https://example.com/", {"signal": signal}, lookup, request))

    def test_server_bytes_are_not_reachable(self) -> None:
        for wire, code in (
            (b"SECRET\r\n\r\n", "RESPONSE_PROTOCOL"),
            (b"HTTP/1.1 200 OK\r\nContent-Encoding: gzip\r\nContent-Length: 6\r\n\r\nSECRET",
             "RESPONSE_ENCODING"),
        ):
            with self.subTest(code=code), loopback([wire]) as port:
                def request(target: ValidatedUrl, peer: str, config: object,
                            remaining: Remaining, port: int = port) -> Response | str:
                    local = ValidatedUrl(f"http://fixture.example:{port}/", "http",
                                         "fixture.example", port, "dns")
                    return request_peer(local, "127.0.0.1", config, remaining)  # type: ignore[arg-type]

                self.check(code, lambda: run_fetch("https://example.com/", {}, lookup, request))

    def test_public_entry_points(self) -> None:
        long = "https://8.8.8.8/" + "SECRET" * 20000
        self.check("HOST", lambda: validate_url("http://[zz]SECRET/"))
        self.check("INVALID_POLICY", lambda: validate_url("https://8.8.8.8/", {"SECRET": 1}))
        self.check("INVALID_POLICY", lambda: safe_fetch("https://8.8.8.8/", SECRET=1))
        self.check("CREDENTIALS", lambda: safe_fetch("https://user:SECRET@example.com/"))
        self.check("CREDENTIALS", lambda: validate_url("https://user:SECRET@example.com/"))
        self.check("ADDRESS", lambda: safe_fetch_httpx("http://127.0.0.1/SECRET"))
        self.check("ADDRESS", lambda: safe_fetch_requests("http://127.0.0.1/SECRET"))
        self.check("ADDRESS", lambda: safe_fetch_httpx(long.replace("8.8.8.8", "127.0.0.1")))

    def test_misuse_errors_hold_no_input_either(self) -> None:
        try:
            safe_fetch("https://user:SECRET@example.com/", "extra")  # type: ignore[call-arg]
        except TypeError as error:
            held = [repr(value) for frame, _ in traceback.walk_tb(error.__traceback__)
                    if "safe_fetch_guard" in frame.f_code.co_filename
                    for value in frame.f_locals.values()]
            self.assertNotIn("SECRET", "".join(held))
        else:
            self.fail("no error raised")


if __name__ == "__main__":
    unittest.main()
