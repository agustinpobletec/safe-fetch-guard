"""ADR 0012: internationalized labels outside the verifiable set are rejected."""

import unittest

from safe_fetch_guard import SafeFetchError, validate_url


class Punycode(unittest.TestCase):
    def test_latin1_labels_are_accepted(self) -> None:
        self.assertEqual(validate_url("https://xn--bcher-kva.example/").href,
                         "https://xn--bcher-kva.example/")

    def test_other_scripts_are_rejected(self) -> None:
        for url in ("https://example.xn--p1ai/", "https://xn--e1afmkfd.example/",
                    "https://xn--nxasmq6b.example/"):
            with self.subTest(url=url), self.assertRaises(SafeFetchError) as caught:
                validate_url(url)
            self.assertEqual(caught.exception.code, "HOST")

    def test_malformed_labels_are_rejected(self) -> None:
        for url in ("https://xn--.example/", "https://xn--a.example/", "https://xn--abc-.example/"):
            with self.subTest(url=url), self.assertRaises(SafeFetchError) as caught:
                validate_url(url)
            self.assertEqual(caught.exception.code, "HOST")
