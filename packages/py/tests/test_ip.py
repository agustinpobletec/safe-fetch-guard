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
