from ipaddress import ip_address
from random import Random
import unittest

from safe_fetch_guard._ip import parse_address


class AddressTests(unittest.TestCase):
    def test_canonical_round_trip(self):
        random = Random(0x5EEDC0DE)
        for bits in (32, 128):
            for _ in range(256):
                value = random.getrandbits(bits)
                canonical = str(ip_address(value))
                self.assertEqual(parse_address(canonical), (bits, value))

    def test_invalid_addresses(self):
        for text in ("", "example.com", "1.2.3.256", "1::2::3", "fe80::1%1"):
            with self.subTest(text=text):
                self.assertIsNone(parse_address(text))

    def test_range_policy(self):
        from safe_fetch_guard._ip import is_public

        for text, expected in (
            ("8.8.8.8", True),
            ("169.254.169.254", False),
            ("168.63.129.16", False),
            ("2606:4700::1", True),
            ("2001:db8::1", False),
        ):
            with self.subTest(text=text):
                address = parse_address(text)
                assert address is not None
                self.assertEqual(is_public(address), expected)

    def test_embedded_ipv4(self):
        from safe_fetch_guard._ip import embedded_ipv4, parse_prefix

        for address_text, prefix_text in (
            ("::ffff:8.8.8.8", "::ffff:0:0/96"),
            ("64:ff9b::808:808", "64:ff9b::/96"),
            ("2001:4860:804::", "2001:4860::/32"),
        ):
            with self.subTest(text=address_text):
                address = parse_address(address_text)
                assert address is not None
                self.assertEqual(
                    embedded_ipv4(address, parse_prefix(prefix_text)),
                    parse_address("8.8.8.8" if prefix_text.endswith("/96") else "8.4.0.0"),
                )
