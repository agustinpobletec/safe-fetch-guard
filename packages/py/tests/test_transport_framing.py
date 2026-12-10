"""Regressions from the second review: surplus, chunk grammar and leading blank lines."""

import unittest

from http_fixture import loopback
from safe_fetch_guard._errors import SafeFetchError
from test_transport import fetch

OK = b"HTTP/1.1 200 OK\r\n"
CHUNKED = OK + b"Transfer-Encoding: chunked\r\n\r\n"


class Framing(unittest.TestCase):
    def assert_protocol(self, wire: bytes, *, method: str = "GET", max_bytes: int = 65536) -> None:
        with loopback([wire], strict=True) as port, \
                self.assertRaises(SafeFetchError) as caught:
            fetch(port, method=method, max_bytes=max_bytes)
        self.assertEqual(caught.exception.code, "RESPONSE_PROTOCOL")

    def assert_status(self, wire: bytes) -> None:
        with loopback([wire]) as port:
            response = fetch(port, max_bytes=65536)
        self.assertEqual(response.status, 200)

    def test_surplus_after_a_bodiless_response(self) -> None:
        for method, head in (
            ("GET", b"HTTP/1.1 204 No Content\r\n\r\n"),
            ("GET", b"HTTP/1.1 304 Not Modified\r\n\r\n"),
            ("HEAD", OK + b"Content-Length: 1\r\n\r\n"),
        ):
            with self.subTest(method=method, head=head):
                self.assert_protocol(head + b"x", method=method)

    def test_surplus_on_the_read_boundary(self) -> None:
        for total in (16383, 16384, 16385):
            head = OK + b"Content-Length: %d\r\n\r\n"
            size = total - len(head % 10000)
            with self.subTest(total=total):
                self.assert_protocol(head % size + b"a" * size + b"EXTRA")

    def test_chunk_extensions(self) -> None:
        for extension in (b";a", b";a=b", b';a="b c"', b";a=b;c", b";a="):
            with self.subTest(accepted=extension):
                self.assert_status(CHUNKED + b"1" + extension + b"\r\nx\r\n0\r\n\r\n")
        for extension in (b";", b';a="x', b";a b", b";;;", b";\xff", b";\ta", b" ;a"):
            with self.subTest(rejected=extension):
                self.assert_protocol(CHUNKED + b"1" + extension + b"\r\nx\r\n0\r\n\r\n")

    def test_oversized_chunk_size_and_trailer_length(self) -> None:
        self.assert_protocol(CHUNKED + b"1" + b"0" * 16 + b"\r\n" + b"a" * 70000)
        self.assert_protocol(CHUNKED + b"0\r\nContent-Length: 5\r\n\r\n")

    def test_blank_lines_before_a_status_line(self) -> None:
        final = OK + b"Content-Length: 0\r\n\r\n"
        self.assert_status(b"\r\n" + final)
        self.assert_status(b"HTTP/1.1 100 Continue\r\n\r\n\r\n" + final)
        self.assert_protocol(b"\r\n" * 9000 + final)


if __name__ == "__main__":
    unittest.main()
