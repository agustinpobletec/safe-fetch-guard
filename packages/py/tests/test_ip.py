from ipaddress import ip_address
from random import Random
import unittest

from safe_fetch_guard._ip import (
    Address, embedded_ipv4, is_public, parse_address, parse_prefix, translation_prefixes,
)


class AddressTests(unittest.TestCase):
    def test_canonical_round_trip(self):
        random = Random(0x5EEDC0DE)
        for bits in (32, 128):
            for _ in range(256):
                value = random.getrandbits(bits)
                canonical = str(ip_address(value))
                self.assertEqual(parse_address(canonical), (bits, value))

    def test_invalid_addresses(self):
        for text in ("", "example.com", "1.2.3.256", "1::2::3", "fe80::1%1",
                     "1.2.3.4.5", "::1.2.3", "::1.2.3.256", "1:2:3:4:5:6:7:8::"):
            with self.subTest(text=text):
                self.assertIsNone(parse_address(text))

    def test_alternate_ipv4_forms(self):
        self.assertEqual(parse_address("0x7f.0.0.1"), parse_address("127.0.0.1"))
        self.assertEqual(parse_address("0177.0.0.1"), parse_address("127.0.0.1"))
        self.assertEqual(parse_address("0x.0.0.1"), parse_address("0.0.0.1"))

    def test_range_policy(self):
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

    def test_prefix_validation(self):
        for text in ("1.2.3.4/", "1.2.3.4/33", "1.2.3.4/24", "::1/129", "text/24"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_prefix(text)

    def test_translation_prefix_validation(self):
        for texts in (("1.2.3.0/24",), ("64:ff9b::/96",), ("2001:db8::/48",),
                      ("2001:db8::/33",)):
            with self.subTest(texts=texts), self.assertRaises(ValueError):
                translation_prefixes(texts)
        self.assertEqual(len(translation_prefixes(("64:ff9b:1::/48",))), 2)

    def test_embedded_suffix_rules(self):
        prefix = parse_prefix("2001:4860:804::/64")
        valid = Address(128, prefix.address.value | (int(ip_address("8.4.0.0")) << 24))
        self.assertEqual(embedded_ipv4(valid, prefix), parse_address("8.4.0.0"))
        self.assertIsNone(embedded_ipv4(Address(128, valid.value | 1), prefix))
        reserved = Address(128, valid.value | (1 << 56))
        self.assertIsNone(embedded_ipv4(reserved, prefix))
        self.assertIsNone(embedded_ipv4(parse_address("2606:4700::1"), prefix))
