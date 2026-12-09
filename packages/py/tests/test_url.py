import unittest

from safe_fetch_guard._url import validate_url
from safe_fetch_guard._errors import SafeFetchError


class UrlTests(unittest.TestCase):
    def test_normalize(self) -> None:
        self.assertEqual(validate_url("HTTPS://Example.Com.:443/a/%2e%2e/ñ?#f").href,
                         "https://example.com/%C3%B1?")

    def test_invalid(self) -> None:
        for url, code in (("http://localhost", "HOST"), ("ftp://example.com", "SCHEME"),
                          ("http://a@example.com", "CREDENTIALS"), ("http://127.0.0.1", "ADDRESS"),
                          ("http://example.com:81", "PORT")):
            with self.subTest(url=url), self.assertRaises(SafeFetchError) as error:
                validate_url(url)
            self.assertEqual(error.exception.code, code)
