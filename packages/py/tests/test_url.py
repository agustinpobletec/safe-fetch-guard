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

    def test_explicit_null_policy_is_invalid(self) -> None:
        with self.assertRaises(SafeFetchError) as error:
            validate_url("https://example.com", None)
        self.assertEqual(error.exception.code, "INVALID_POLICY")

    def test_ambiguous_trailing_numeric_dots(self) -> None:
        with self.assertRaises(SafeFetchError) as caught:
            validate_url("https://8.8.8.8../")
        self.assertEqual(caught.exception.code, "HOST")

    def test_invalid_policy_shapes(self) -> None:
        for policy in (
            [], {"unknown": True}, {"allowed_schemes": "http"},
            {"allowed_schemes": [True]}, {"allowed_schemes": ["ftp"]},
            {"mixed_dns_answers": "any"}, {"allowed_ports": {"tcp": [80]}},
            {"allowed_ports": {"https": [0]}}, {"allowlist": {"hosts": [""]}},
            {"allowlist": {"hosts": ["example.1"]}},
            {"denylist": {"cidrs": ["8.8.8.8/24"]}},
        ):
            with self.subTest(policy=policy), self.assertRaises(SafeFetchError) as error:
                validate_url("https://example.com", policy)
            self.assertEqual(error.exception.code, "INVALID_POLICY")

    def test_policy_order_and_effective_address(self) -> None:
        cases = (
            ("https://example.com", {"allowed_schemes": []}, "SCHEME"),
            ("https://example.com", {"allowlist": {"hosts": []}}, "HOST"),
            ("https://8.8.8.8", {"denylist": {"hosts": ["8.8.8.8"]}}, "HOST"),
            ("https://[::ffff:808:808]", {"denylist": {"hosts": ["8.8.8.8"]}}, "ADDRESS"),
            ("https://[::ffff:808:808]", {"denylist": {"cidrs": ["8.8.8.0/24"]}}, "ADDRESS"),
            ("https://8.8.8.8", {"allowlist": {"cidrs": []}}, "ADDRESS"),
        )
        for url, policy, code in cases:
            with self.subTest(url=url, policy=policy), self.assertRaises(SafeFetchError) as error:
                validate_url(url, policy)
            self.assertEqual(error.exception.code, code)
        target = validate_url("http://example.com:8080", {"allowed_ports": {"http": [8080]}})
        self.assertEqual(target.href, "http://example.com:8080/")
        self.assertEqual(validate_url("http://[2606:4700::1]/").host_kind, "ipv6")

    def test_malformed_inputs(self) -> None:
        for url, code in (
            ("", "INVALID_URL"), ("relative", "INVALID_URL"), ("http://a b", "INVALID_URL"),
            ("http://a%", "HOST"), ("http://[1]", "INVALID_URL"), ("http://example.12", "INVALID_URL"),
            ("http://example.com:65536", "INVALID_URL"), ("http://[bad", "HOST"),
            ("http://foo.localhost", "HOST"), ("http://xn--abc.example", "HOST"),
        ):
            with self.subTest(url=url), self.assertRaises(SafeFetchError) as error:
                validate_url(url)
            self.assertEqual(error.exception.code, code)

    def test_unparseable_hosts_and_ports_precede_name_checks(self) -> None:
        for url in ("https://a.b<co", "http://a.b>co", "http://a.b^co", "http://a.b|co",
                    "http://^", "http://|", "http://a:65536", "http://a:99999999",
                    "http://xn--abc.example:65536", "http://localhost:65536"):
            with self.subTest(url=url), self.assertRaises(SafeFetchError) as error:
                validate_url(url)
            self.assertEqual(error.exception.code, "INVALID_URL")
        # Names that parse but are not permitted keep the HOST code.
        for url in ('http://a.b"co', "http://a.b{co", "http://a:65535", "http://a%7c.com"):
            with self.subTest(url=url), self.assertRaises(SafeFetchError) as error:
                validate_url(url)
            self.assertEqual(error.exception.code, "HOST")

    def test_paths(self) -> None:
        for path, expected in (
            ("/a/b/.", "/a/b/"), ("/..", "/"), ("/%2E%2E/b//c", "/b//c"),
            ("/a?q='", "/a?q=%27"), ("/a^b", "/a%5Eb"),
        ):
            self.assertEqual(validate_url("https://example.com" + path).href,
                             "https://example.com" + expected)

    def test_stable_ascii_idna_round_trip(self) -> None:
        self.assertEqual(validate_url("https://xn--bcher-kva.example").hostname,
                         "xn--bcher-kva.example")
