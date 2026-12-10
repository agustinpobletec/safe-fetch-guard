"""Gaps found by comparing with a parallel integration of the same port."""

import copy
from ipaddress import IPv6Address
import pickle
from random import Random
import unittest
from unittest.mock import patch

from http_fixture import loopback
from safe_fetch_guard import SafeFetchError, validate_url
from safe_fetch_guard._fetch import run_fetch
from safe_fetch_guard._ip import Address, format_address
from test_transport import fetch


class ParityGaps(unittest.TestCase):
    def test_errors_survive_pickle_and_copy(self) -> None:
        for error in (SafeFetchError("HOST"), SafeFetchError("INVALID_POLICY", "headers")):
            for clone in (pickle.loads(pickle.dumps(error)), copy.copy(error)):
                self.assertEqual((clone.code, str(clone)), (error.code, str(error)))

    def test_addresses_are_written_without_the_dotted_mapped_form(self) -> None:
        # CPython 3.13 prints IPv4-mapped addresses dotted; the reference never does.
        with patch.object(IPv6Address, "__str__", lambda self: "::ffff:8.8.8.8"):
            self.assertEqual(validate_url("http://[::ffff:808:808]/").href,
                             "http://[::ffff:808:808]/")
        for text in ("::", "::1", "1::", "1:0:0:2::3", "1::2:0:0:3:4", "2001:db8::1:0"):
            value = int(IPv6Address(text))
            self.assertEqual(format_address(Address(128, value)), text)
        random = Random(0x5EEDC0DE)
        for _ in range(2000):
            value = random.getrandbits(128) & random.getrandbits(128) & random.getrandbits(128)
            if value >> 32 != 0xFFFF:
                self.assertEqual(format_address(Address(128, value)).count("."), 0)
                self.assertEqual(int(IPv6Address(format_address(Address(128, value)))), value)

    def test_a_malformed_redirect_target_is_reported_before_the_downgrade(self) -> None:
        for location, code in (
            ("http://[zz]/", "HOST"),
            ("http://u@8.8.8.8/", "CREDENTIALS"),
            ("http://127.0.0.1/", "REDIRECT"),
            ("ftp://8.8.8.8/", "SCHEME"),
        ):
            with self.subTest(location=location), self.assertRaises(SafeFetchError) as caught:
                run_fetch("https://8.8.8.8/", {}, lambda name: [],
                          lambda *args, target=location: target)
            self.assertEqual(caught.exception.code, code)

    def test_two_trailing_dots_are_a_host_error_before_url_syntax(self) -> None:
        for url in ("http://>..", "http://a<b..", 'http://^">..'):
            with self.subTest(url=url), self.assertRaises(SafeFetchError) as caught:
                validate_url(url)
            self.assertEqual(caught.exception.code, "HOST")

    def test_a_padded_address_beyond_the_length_limit_is_a_host_error(self) -> None:
        for url, code in (("http://0x" + "0" * 260 + "1/", "HOST"),
                          ("http://" + "9" * 300 + "/", "INVALID_URL")):
            with self.subTest(url=url[:20]), self.assertRaises(SafeFetchError) as caught:
                validate_url(url)
            self.assertEqual(caught.exception.code, code)

    def test_interim_responses_follow_the_reference_connection_rules(self) -> None:
        ok = b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok"
        for line, fields in (
            (b"HTTP/1.1", b"Connection: close\r\n"),
            (b"HTTP/1.1", b"Proxy-Connection: close\r\n"),
            (b"HTTP/1.1", b"Content-Length: 1\r\nContent-Length: 1\r\n"),
            (b"HTTP/1.1", b"Content-Length: x\r\n"),
            (b"HTTP/1.0", b""),
            (b"HTTP/0.9", b""),
            (b"HTTP/2.0", b""),
        ):
            wire = line + b" 103 Early\r\n" + fields + b"\r\n" + ok
            with self.subTest(wire=wire), loopback([wire], strict=True) as port:
                with self.assertRaises(SafeFetchError) as caught:
                    fetch(port)
                self.assertEqual(caught.exception.code, "RESPONSE_PROTOCOL")
        wire = b"HTTP/1.0 103 Early\r\nConnection: keep-alive\r\n\r\n" + ok
        with loopback([wire]) as port:
            response = fetch(port)
            assert not isinstance(response, str)
            self.assertEqual(response.body, b"ok")

    def test_response_whitespace_matches_the_reference(self) -> None:
        def get(wire: bytes) -> object:
            with loopback([wire]) as port:
                return fetch(port)

        ok = b"Content-Length: 2\r\n\r\nok"
        for value in (b"chunked\t", b"chunked \t", b"chunked\xa0"):
            wire = (b"HTTP/1.1 200 OK\r\nTransfer-Encoding: " + value
                    + b"\r\n\r\n2\r\nok\r\n0\r\n\r\n")
            with self.subTest(value=value), loopback([wire], strict=True) as port, \
                    self.assertRaises(SafeFetchError) as caught:
                fetch(port)
            self.assertEqual(caught.exception.code, "RESPONSE_PROTOCOL")
        with self.assertRaises(SafeFetchError) as caught:
            get(b"HTTP/1.1 301 M\r\nLocation: \xa0\r\n\r\n")
        self.assertEqual(caught.exception.code, "REDIRECT")
        for line, reason in ((b"200  OK  ", " OK  "), (b"200 \tOK\t", "\tOK\t")):
            response = get(b"HTTP/1.1 " + line + b"\r\n" + ok)
            self.assertEqual(getattr(response, "reason", None), reason)
        response = get(b"HTTP/1.1 200 OK\r\nConnection: \xa0x\xa0\r\nx: 1\r\n" + ok)
        self.assertEqual(getattr(response, "headers", None), ())


if __name__ == "__main__":
    unittest.main()
