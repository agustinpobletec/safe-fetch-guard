"""Response head and body framing, matched to the TypeScript transport's codes."""

import gzip
import unittest
import zlib

from http_fixture import loopback
from safe_fetch_guard._errors import SafeFetchError
from safe_fetch_guard._transport import Response
from test_transport import fetch

OK = b"HTTP/1.1 200 OK\r\n"
CHUNKED = OK + b"Transfer-Encoding: chunked\r\n\r\n"
SIZED = OK + b"Content-Length: 2\r\n"


class Framing(unittest.TestCase):
    def exchange(self, wire: bytes, **options: object) -> Response | str:
        with loopback([wire]) as port:
            return fetch(port, **options)

    def rejects(self, code: str, *wires: bytes, **options: object) -> None:
        for wire in wires:
            with self.subTest(wire=wire[:80], length=len(wire)):
                with loopback([wire], strict=True) as port, \
                        self.assertRaises(SafeFetchError) as caught:
                    fetch(port, **options)
                self.assertEqual(caught.exception.code, code)

    def body(self, wire: bytes, expected: bytes | None, status: int = 200,
             **options: object) -> Response:
        response = self.exchange(wire, **options)
        assert isinstance(response, Response)
        self.assertEqual((response.status, response.body), (status, expected))
        return response

    def test_incomplete_head_is_a_protocol_error(self) -> None:
        self.rejects("RESPONSE_PROTOCOL", b"", b"HTTP/1.1 2", OK, SIZED,
                     b"HTTP/1.1 302 Found\r\nLocation: /pa",
                     b"HTTP/1.1 302 Found\r\nLocation: /path\r\n",
                     b"HTTP/1.1 103 Early Hints\r\n\r\n")

    def test_truncated_or_surplus_bodies(self) -> None:
        self.rejects(
            "RESPONSE_PROTOCOL",
            SIZED + b"\r\no",
            SIZED + b"\r\nokEXTRA",
            OK + b"Content-Length: " + b"0" * 4300 + b"2\r\n\r\nokEXTRA",
            OK + b"Content-Length: " + b"9" * 5000 + b"\r\n\r\nok",
            CHUNKED + b"2\r\nok\r\n",
            CHUNKED + b"2\r\nok\r\n0",
            CHUNKED + b"2\r\nok\r\n0\r\n",
            CHUNKED + b"2\r\no",
            CHUNKED + b"2\r\nok\r\n0\r\n\r\nJUNK",
        )
        self.body(OK + b"Content-Length: " + b"0" * 4300 + b"2\r\n\r\nok", b"ok")
        self.body(OK + b"\r\nunframed", b"unframed")

    def test_strict_status_line(self) -> None:
        self.rejects(
            "RESPONSE_PROTOCOL",
            *(line + b"\r\nContent-Length: 0\r\n\r\n" for line in (
                b"HTTP/1.1 +200 OK", b"HTTP/1.1 2_00 OK", b"HTTP/1.1 0200 OK",
                b"HTTP/1.1  200 OK", b"HTTP/1.9 200 OK", b"HTTP/1.1 099 X",
                b"HTTP/1.1 600 X", b"HTTP/1.1 700 X", b"HTTP/1.1 999 X",
                b"HTTP/1.1 200 O\x00K", b"HTTP/1.1 200 O\rK", b"HTTP/1.1 101 Switching",
            )),
            b"HTTP/1.1 101 Switching\r\nUpgrade: x\r\nConnection: upgrade\r\n\r\n",
            b"garbage\r\n\r\n",
        )
        for line in (b"HTTP/1.0 200 OK", b"HTTP/0.9 200 OK", b"HTTP/2.0 200 OK",
                     b"HTTP/1.1 200", b"HTTP/1.1 599 \xe9"):
            with self.subTest(line=line):
                response = self.exchange(line + b"\r\nContent-Length: 0\r\n\r\n")
                assert isinstance(response, Response)

    def test_strict_field_lines(self) -> None:
        self.rejects(
            "RESPONSE_PROTOCOL",
            *(SIZED + field + b"\r\n\r\nok" for field in (
                b"X-A: a\rX-Injected: yes", b"X-A: a\r\n b", b" X-A: b", b"X-A: a\x00b",
                b"X-A: a\x7fb", b"X-A : b", b": b", b"From someone", b"no-colon",
            )),
            b"HTTP/1.1 302 F\r\nX-A: a\rLocation: /next\r\n\r\n",
            OK + b"Content-Length: 0\r\rok\r\n\r\n",
            b"HTTP/1.1 200 OK\nContent-Length: 2\n\nok",
            OK + b"Content-Length: \r\n\r\n",
        )

    def test_optional_whitespace_is_not_part_of_a_value(self) -> None:
        response = self.body(OK + b"Content-Length: 2 \t\r\nX-V:  v \t\r\n\r\nok", b"ok")
        self.assertEqual(response.headers, (("x-v", "v"),))
        self.body(OK + b"Transfer-Encoding: chunked \r\n\r\n2\r\nok\r\n0\r\n\r\n", b"ok")
        self.assertEqual(
            self.exchange(b"HTTP/1.1 302 F\r\nLocation: /next \t\r\n\r\n"), "/next")
        self.rejects("REDIRECT", b"HTTP/1.1 302 F\r\nLocation:  \t\r\n\r\n")

    def test_strict_chunks(self) -> None:
        self.rejects(
            "RESPONSE_PROTOCOL",
            *(CHUNKED + size + b"\r\nok\r\n0\r\n\r\n"
              for size in (b"0x2", b"+2", b"0_2", b" 2 ", b"2 ", b"2 ;a=b", b"2;a=\x01", b"",
                           b"2;" + b"a" * 60000)),
            CHUNKED + b"2\r\nokXX0\r\n\r\n",
            CHUNKED + b"2\nok\n0\n\n",
            CHUNKED + b"2\r\nok\r\n0\r\njunk\r\n\r\n",
            CHUNKED + b"2\r\nok\r\n0\r\n" + b"X: y\r\n" * 20000 + b"\r\n",
        )
        self.body(CHUNKED + b"0002;a=b\r\nok\r\n0\r\nX-T: 1\r\n\r\n", b"ok")
        extended = (b"1;" + b"a" * 9000 + b"\r\no\r\n") * 3
        self.body(CHUNKED + extended + b"0\r\n\r\n", b"ooo")

    def test_interim_responses_are_skipped(self) -> None:
        final = b"HTTP/1.1 200 OK\r\nContent-Length: 4\r\n\r\nreal"
        for status in (b"100", b"102", b"103", b"199"):
            interim = b"HTTP/1.1 " + status + b" I\r\nContent-Length: 9\r\nX-I: 1\r\n\r\n"
            with self.subTest(status=status):
                response = self.body(interim * 2 + final, b"real")
                self.assertEqual(response.headers, ())
        self.assertEqual(self.exchange(
            b"HTTP/1.1 103 E\r\n\r\nHTTP/1.1 302 F\r\nLocation: /n\r\n\r\n"), "/n")
        # Interim heads share the single 16 KiB head budget.
        self.rejects("RESPONSE_PROTOCOL", b"HTTP/1.1 100 Continue\r\n\r\n" * 700 + final)

    def test_head_budget_is_bytes_not_a_line_count(self) -> None:
        self.body(SIZED + b"a:\r\n" * 300 + b"\r\nok", b"ok")
        self.rejects("RESPONSE_PROTOCOL", SIZED + b"a:\r\n" * 5000 + b"\r\nok",
                     OK + b"X: " + b"a" * 20000)

    def test_bodyless_statuses(self) -> None:
        self.body(b"HTTP/1.1 304 NM\r\nContent-Length: 5\r\n\r\n", None, 304)
        self.body(b"HTTP/1.1 204 NC\r\n\r\n", None, 204)
        self.body(b"HTTP/1.1 205 R\r\nContent-Length: 2\r\n\r\nab", None, 205)
        self.body(b"HTTP/1.1 205 R\r\n\r\nab", None, 205)
        self.body(SIZED + b"\r\n", None, method="HEAD")
        self.rejects("RESPONSE_PROTOCOL", b"HTTP/1.1 205 R\r\nContent-Length: 5\r\n\r\nab")

    def test_empty_query_is_not_sent(self) -> None:
        for path, sent in (("/p?", b"/p"), ("/p?#f", b"/p"), ("/p?a=1", b"/p?a=1")):
            requests: list[bytes] = []
            with self.subTest(path=path), loopback([SIZED + b"\r\nok"], requests) as port:
                fetch(port, path=path)
                self.assertTrue(requests[0].startswith(b"GET " + sent + b" HTTP/1.1\r\n"))

    def test_corrupt_codings(self) -> None:
        packed = gzip.compress(b"hello")
        for coding, payload in (
            (b"gzip", b"not gzip"), (b"gzip", b""), (b"gzip", packed[:-1]),
            (b"gzip", packed + b"junk"), (b"gzip", packed + b"\0\0"),
            (b"deflate", zlib.compress(b"hello")[2:-4]),
            (b"deflate", zlib.compress(b"hello") + b"extra"),
        ):
            head = OK + b"Content-Encoding: %s\r\nContent-Length: %d\r\n\r\n" % (coding, len(payload))
            self.rejects("RESPONSE_ENCODING", head + payload)
        self.rejects("RESPONSE_ENCODING",
                     OK + b"Content-Encoding: br\r\nContent-Length: 1\r\n\r\nx")
    def test_framing_errors_outrank_a_corrupt_coding(self) -> None:
        sized = OK + b"Content-Encoding: gzip\r\nContent-Length: 40000\r\n\r\n"
        chunked = OK + b"Content-Encoding: gzip\r\nTransfer-Encoding: chunked\r\n\r\n"
        self.rejects("RESPONSE_PROTOCOL", sized + b"not gzip",
                     sized + b"x" * 30000,
                     chunked + b"8\r\nnot gzip\r\n",
                     chunked + b"8\r\nnot gzip\r\n0x\r\n\r\n",
                     max_bytes=65536)
        # Draining a corrupt body stays bounded by the response limit.
        self.rejects("RESPONSE_ENCODING", sized + b"x" * 40000, max_bytes=1024)


if __name__ == "__main__":
    unittest.main()
