import unittest
import gzip
from safe_fetch_guard._errors import SafeFetchError
from safe_fetch_guard._transport import decode


class Decoding(unittest.TestCase):
    def test_members(self) -> None:
        wire = gzip.compress(b"a") + gzip.compress(b"bc")
        self.assertEqual(decode(iter([wire]), "gzip", 3), b"abc")
        with self.assertRaises(SafeFetchError) as caught:
            decode(iter([wire]), "gzip", 2)
        self.assertEqual(caught.exception.code, "RESPONSE_LIMIT")
        with self.assertRaises(SafeFetchError):
            decode(iter([wire[:-1]]), "gzip", 3)
