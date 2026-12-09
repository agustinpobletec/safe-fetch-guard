"""Compare the exact ordered range snapshots used by both language cores."""

from pathlib import Path
import re
import unittest

from safe_fetch_guard import _ip


class RangeParity(unittest.TestCase):
    def test_reference_prefixes(self) -> None:
        root = Path(__file__).resolve().parents[3]
        source = (root / "packages/ts/src/ip.ts").read_text(encoding="utf-8")
        for name, ranges in (("blocked", _ip._BLOCKED), ("allocated", _ip._ALLOCATED)):
            with self.subTest(table=name):
                match = re.search(r"const " + name + r" = table\(`([^`]+)`\)", source)
                self.assertIsNotNone(match)
                assert match is not None
                expected = tuple(_ip.parse_prefix(item) for item in match[1].split())
                self.assertEqual(expected, ranges)
