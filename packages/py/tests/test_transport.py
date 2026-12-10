import errno
import gzip
import socket
import unittest
import zlib
from unittest.mock import patch

from http_fixture import loopback
from safe_fetch_guard._errors import SafeFetchError
from safe_fetch_guard._options import snapshot_options
from safe_fetch_guard._transport import DialFailure, Response, decode, request_peer
from safe_fetch_guard._url import ValidatedUrl


def target(port: int, *, path: str = "/check", host: str = "fixture.example",
           scheme: str = "http", include_port: bool = True) -> ValidatedUrl:
    authority = f"{host}:{port}" if include_port else host
    return ValidatedUrl(f"{scheme}://{authority}{path}", scheme, host, port,
                        "ipv4" if host == "127.0.0.1" else "dns")


def fetch(port: int, *, method: str = "GET", max_bytes: int = 1024,
          **parts: object) -> Response | str:
    return request_peer(target(port, **parts), "127.0.0.1",
                        snapshot_options({"method": method, "max_response_bytes": max_bytes}),
                        lambda: 3.0)


class Decoding(unittest.TestCase):
    def test_members(self) -> None:
        wire = gzip.compress(b"a") + gzip.compress(b"bc")
        self.assertEqual(decode(iter([wire]), "gzip", 3), b"abc")
        with self.assertRaises(SafeFetchError) as caught:
            decode(iter([wire]), "gzip", 2)
        self.assertEqual(caught.exception.code, "RESPONSE_LIMIT")
        with self.assertRaises(SafeFetchError) as caught:
            decode(iter([wire[:-1]]), "gzip", 3)
        self.assertEqual(caught.exception.code, "RESPONSE_ENCODING")

    def test_identity_bounds(self) -> None:
        self.assertEqual(decode(iter([b"ab"]), "identity", 2), b"ab")
        with self.assertRaises(SafeFetchError) as caught:
            decode(iter([b"abc"]), "identity", 2)
        self.assertEqual(caught.exception.code, "RESPONSE_LIMIT")

    def test_deflate_and_errors(self) -> None:
        self.assertEqual(decode(iter([zlib.compress(b"ok")]), "deflate", 2), b"ok")
        for coding, chunks in (
            ("br", [b"x"]),
            ("unknown", [b"x"]),
            ("deflate", [zlib.compress(b"a") + b"extra"]),
            ("gzip", [b"not gzip"]),
        ):
            with self.subTest(coding=coding), self.assertRaises(SafeFetchError) as caught:
                decode(iter(chunks), coding, 10)
            self.assertEqual(caught.exception.code, "RESPONSE_ENCODING")


class Transport(unittest.TestCase):
    def test_exact_headers_and_response_hygiene(self) -> None:
        requests: list[bytes] = []
        wire = (b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: keep-alive\r\n"
                b"Keep-Alive: timeout=5\r\nX-Secret: hidden\r\nContent-Type: text/plain\r\n\r\nok")
        with loopback([wire], requests) as port:
            response = fetch(port, path="/a?b=1", include_port=False)
        self.assertIsInstance(response, Response)
        assert isinstance(response, Response)
        self.assertEqual(response.body, b"ok")
        self.assertEqual(response.headers, (("x-secret", "hidden"),
                                            ("content-type", "text/plain")))
        self.assertTrue(requests[0].startswith(b"GET /a?b=1 HTTP/1.1\r\n"))
        self.assertIn(b"Host: fixture.example\r\n", requests[0])
        self.assertIn(b"User-Agent: safe-fetch-guard/0.1.0\r\n", requests[0])
        self.assertIn(b"Accept: */*\r\n", requests[0])
        self.assertIn(b"Accept-Encoding: gzip, deflate\r\n", requests[0])
        self.assertIn(b"Connection: close\r\n\r\n", requests[0])
        self.assertNotIn(b"Authorization", requests[0])
        self.assertNotIn(b"Cookie", requests[0])

    def test_nondefault_host_and_head(self) -> None:
        requests: list[bytes] = []
        wire = b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\n"
        with loopback([wire], requests) as port:
            response = fetch(port, method="HEAD", path="/")
        assert isinstance(response, Response)
        self.assertIsNone(response.body)
        self.assertIn(f"Host: fixture.example:{port}\r\n".encode(), requests[0])
        self.assertTrue(requests[0].startswith(b"HEAD / HTTP/1.1\r\n"))

    def test_bodyless_statuses(self) -> None:
        for status in (204, 205, 304):
            wire = f"HTTP/1.1 {status} No Content\r\n\r\n".encode()
            with loopback([wire]) as port:
                response = fetch(port)
            assert isinstance(response, Response)
            self.assertEqual(response.status, status)
            self.assertIsNone(response.body)

    def test_content_codings(self) -> None:
        payload = b"payload"
        for coding, body in (("gzip", gzip.compress(payload)),
                             ("deflate", zlib.compress(payload))):
            wire = (f"HTTP/1.1 200 OK\r\nContent-Encoding: {coding}\r\n"
                    f"Content-Length: {len(body)}\r\n\r\n").encode() + body
            with loopback([wire]) as port:
                response = fetch(port)
            assert isinstance(response, Response)
            self.assertEqual(response.body, payload)
            self.assertEqual(response.headers, ())
        for coding in ("br", "gzip, deflate"):
            wire = (f"HTTP/1.1 200 OK\r\nContent-Encoding: {coding}\r\n"
                    "Content-Length: 0\r\n\r\n").encode()
            with loopback([wire]) as port, self.assertRaises(SafeFetchError) as caught:
                fetch(port)
            self.assertEqual(caught.exception.code, "RESPONSE_ENCODING")

    def test_redirect_responses(self) -> None:
        for status in (301, 302, 303, 307, 308):
            wire = f"HTTP/1.1 {status} Redirect\r\nLocation: https://other.example/\r\n\r\n".encode()
            with loopback([wire]) as port:
                self.assertEqual(fetch(port), "https://other.example/")
        for extra in (b"", b"Location: \r\n", b"Location: a\r\nLocation: b\r\n"):
            wire = b"HTTP/1.1 302 Found\r\n" + extra + b"\r\n"
            with self.subTest(extra=extra), loopback([wire]) as port, \
                    self.assertRaises(SafeFetchError) as caught:
                fetch(port)
            self.assertEqual(caught.exception.code, "REDIRECT")

    def test_content_length_validation(self) -> None:
        chunked = b"2\r\nok\r\n0\r\n\r\n"
        for headers, body in (
            (b"Content-Length: nope\r\n", b"ok"),
            (b"Content-Length: 2\r\nContent-Length: 2\r\n", b"ok"),
            (b"Transfer-Encoding: chunked\r\nContent-Length: 2\r\n", chunked),
            (b"Transfer-Encoding: identity\r\n", b"ok"),
        ):
            wire = b"HTTP/1.1 200 OK\r\n" + headers + b"\r\n" + body
            with self.subTest(headers=headers), loopback([wire], strict=True) as port, \
                    self.assertRaises(SafeFetchError) as caught:
                fetch(port)
            self.assertEqual(caught.exception.code, "RESPONSE_PROTOCOL")

    def test_chunked_response(self) -> None:
        wire = (b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n"
                b"2\r\nok\r\n0\r\n\r\n")
        with loopback([wire]) as port:
            response = fetch(port)
        assert isinstance(response, Response)
        self.assertEqual(response.body, b"ok")

    def test_truncated_responses(self) -> None:
        short = b"HTTP/1.1 200 OK\r\nContent-Length: 10\r\n\r\nok"
        with loopback([short], strict=True) as port, \
                self.assertRaises(SafeFetchError) as caught:
            fetch(port)
        self.assertEqual(caught.exception.code, "RESPONSE_PROTOCOL")
        payload = gzip.compress(b"ok")[:-2]
        for length, code in ((len(payload), "RESPONSE_ENCODING"), (5, "RESPONSE_PROTOCOL")):
            head = b"HTTP/1.1 200 OK\r\nContent-Encoding: gzip\r\nContent-Length: %d\r\n\r\n" % length
            with self.subTest(length=length), loopback([head + payload], strict=True) as port, \
                    self.assertRaises(SafeFetchError) as caught:
                fetch(port)
            self.assertEqual(caught.exception.code, code)

    def test_byte_limits(self) -> None:
        wire = b"HTTP/1.1 200 OK\r\nContent-Length: 3\r\n\r\nabc"
        with loopback([wire]) as port, self.assertRaises(SafeFetchError) as caught:
            fetch(port, max_bytes=2)
        self.assertEqual(caught.exception.code, "RESPONSE_LIMIT")
        wire = b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nab"
        with loopback([wire]) as port:
            response = fetch(port, max_bytes=2)
        assert isinstance(response, Response)
        self.assertEqual(response.body, b"ab")
        body = gzip.compress(b"a" * 100)
        wire = (f"HTTP/1.1 200 OK\r\nContent-Encoding: gzip\r\n"
                f"Content-Length: {len(body)}\r\n\r\n").encode() + body
        with loopback([wire]) as port, self.assertRaises(SafeFetchError) as caught:
            fetch(port, max_bytes=10)
        self.assertEqual(caught.exception.code, "RESPONSE_LIMIT")

    def test_header_budget(self) -> None:
        wire = b"HTTP/1.1 200 OK\r\nX-Big: " + b"a" * 20000 + b"\r\n\r\n"
        with loopback([wire], strict=True) as port, self.assertRaises(SafeFetchError) as caught:
            fetch(port)
        self.assertEqual(caught.exception.code, "RESPONSE_PROTOCOL")

    def test_malformed_status_line(self) -> None:
        with loopback([b"not http\r\n\r\n"], strict=True) as port, \
                self.assertRaises(SafeFetchError) as caught:
            fetch(port)
        self.assertEqual(caught.exception.code, "RESPONSE_PROTOCOL")

    def test_connection_failures(self) -> None:
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
        with self.assertRaises(DialFailure):
            fetch(port)
        with patch("socket.socket.connect", side_effect=OSError(errno.EACCES, "denied")), \
                self.assertRaises(SafeFetchError) as caught:
            fetch(port)
        self.assertEqual(caught.exception.code, "CONNECTION")

    def test_deadline_before_connect(self) -> None:
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
        with patch("socket.socket.connect", side_effect=AssertionError("dialed")):
            with self.assertRaises(SafeFetchError) as caught:
                request_peer(target(port), "127.0.0.1", snapshot_options({}),
                             lambda: (_ for _ in ()).throw(SafeFetchError("TIMEOUT")))
        self.assertEqual(caught.exception.code, "TIMEOUT")
