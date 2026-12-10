"""Seeded parser properties, mirroring packages/ts/test/ip.property.test.mjs."""

from ipaddress import IPv6Address
from random import Random
import unittest

from safe_fetch_guard import SafeFetchError, validate_url
from safe_fetch_guard._ip import Address, parse_address

SEED = 0x5EEDC0DE


def ipv4_text(value: int) -> str:
    return ".".join(str(value >> shift & 255) for shift in (24, 16, 8, 0))


def ipv4_spellings(value: int) -> tuple[str, ...]:
    a, b, c, d = (value >> shift & 255 for shift in (24, 16, 8, 0))
    return (
        ipv4_text(value),
        str(value),
        f"0x{value:x}",
        f"0{value:o}",
        ".".join(f"0x{part:x}" for part in (a, b, c, d)),
        f"{a}.{b}.{value & 0xFFFF}",
        f"{a}.{value & 0xFFFFFF}",
        f"{a}.{b}.{c}.{d}.",
    )


def classification(host: str) -> str:
    try:
        validate_url(f"http://{host}/")
    except SafeFetchError as error:
        return error.code
    return "allowed"


class ParserPropertyTests(unittest.TestCase):
    def test_ipv4_spellings_share_value_and_classification(self) -> None:
        random = Random(SEED)
        for _ in range(256):
            value = random.getrandbits(32)
            canonical = ipv4_text(value)
            expected = classification(canonical)
            for spelling in ipv4_spellings(value):
                with self.subTest(value=value, spelling=spelling):
                    self.assertEqual(parse_address(spelling), Address(32, value))
                    self.assertEqual(classification(spelling), expected)
            for embedded in (f"::ffff:{canonical}", f"64:ff9b::{value >> 16:x}:{value & 0xFFFF:x}"):
                with self.subTest(value=value, embedded=embedded):
                    self.assertEqual(classification(f"[{embedded}]"), expected)

    def test_ipv6_compressed_and_expanded_forms_agree(self) -> None:
        random = Random(SEED)
        for _ in range(256):
            value = random.getrandbits(128)
            compressed = str(IPv6Address(value))
            expanded = IPv6Address(value).exploded
            with self.subTest(address=compressed):
                self.assertEqual(parse_address(compressed), Address(128, value))
                self.assertEqual(parse_address(expanded), Address(128, value))
                self.assertEqual(
                    classification(f"[{expanded}]"), classification(f"[{compressed}]")
                )

    def test_arbitrary_input_only_raises_the_public_error(self) -> None:
        random = Random(SEED)
        alphabet = "0123456789abcdefABCDEFxX.:/%[]@#?\\ \t-"
        for _ in range(2000):
            text = "".join(random.choice(alphabet) for _ in range(random.randrange(60)))
            with self.subTest(text=text):
                parse_address(text)
                for url in (text, f"http://{text}/"):
                    try:
                        validate_url(url)
                    except SafeFetchError:
                        pass


if __name__ == "__main__":
    unittest.main()
