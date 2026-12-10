"""Gaps found by comparing with a parallel integration of the same port."""

import copy
from ipaddress import IPv6Address
import pickle
from random import Random
import unittest
from unittest.mock import patch

from safe_fetch_guard import SafeFetchError, validate_url
from safe_fetch_guard._fetch import run_fetch
from safe_fetch_guard._ip import Address, format_address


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


if __name__ == "__main__":
    unittest.main()
