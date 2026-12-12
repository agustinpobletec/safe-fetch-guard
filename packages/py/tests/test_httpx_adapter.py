import unittest
from unittest.mock import patch

from safe_fetch_guard._errors import SafeFetchError
from safe_fetch_guard._transport import Response
from safe_fetch_guard.adapters.httpx import safe_fetch_httpx


class HttpxAdapterTests(unittest.TestCase):
    def test_native_response(self) -> None:
        guarded = Response(200, "OK", (("Content-Type", "application/json"),),
                           b'{"ok": true}', "https://example.com/final")
        with patch("safe_fetch_guard.adapters.httpx.safe_fetch", return_value=guarded):
            response = safe_fetch_httpx("https://example.com/a")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"], "application/json")
        self.assertEqual(response.content, b'{"ok": true}')
        self.assertEqual(response.json(), {"ok": True})
        self.assertEqual(response.url, "https://example.com/final")
        self.assertEqual(response.request.method, "GET")

    def test_obs_text_headers(self) -> None:
        guarded = Response(200, "OK", (("x-a", "caf\xe9"), ("vary", "A"), ("vary", "B"),
                                       ("content-type", "text/html; charset=\xe9")), b"ok")
        with patch("safe_fetch_guard.adapters.httpx.safe_fetch", return_value=guarded):
            response = safe_fetch_httpx("https://example.com/")
        self.assertIn((b"x-a", b"caf\xe9"), response.headers.raw)
        self.assertEqual(response.headers.get_list("vary"), ["A", "B"])
        self.assertEqual(response.content, b"ok")

    def test_unrepresentable_urls_are_rejected_before_fetching(self) -> None:
        with patch("safe_fetch_guard.adapters.httpx.safe_fetch") as guarded, \
                self.assertRaises(SafeFetchError) as caught:
            safe_fetch_httpx("https://example.com/" + "a" * 70000)
        guarded.assert_not_called()
        self.assertEqual(caught.exception.code, "INVALID_URL")
        self.assertIsNone(caught.exception.__context__)

    def test_construction_failures_are_stable_errors(self) -> None:
        guarded = Response(200, "OK", (), b"", "https://example.com/" + "a" * 70000)
        with patch("safe_fetch_guard.adapters.httpx.safe_fetch", return_value=guarded), \
                self.assertRaises(SafeFetchError) as caught:
            safe_fetch_httpx("https://example.com/")
        self.assertEqual(caught.exception.code, "RESPONSE_PROTOCOL")
        self.assertIsNone(caught.exception.__context__)

    def test_head_and_missing_body(self) -> None:
        guarded = Response(204, "No Content", (), None)
        with patch("safe_fetch_guard.adapters.httpx.safe_fetch", return_value=guarded):
            response = safe_fetch_httpx("https://example.com/", method="HEAD")
        self.assertEqual(response.content, b"")
        self.assertEqual(response.request.method, "HEAD")

    def test_option_and_transport_errors_propagate(self) -> None:
        with patch("safe_fetch_guard.adapters.httpx.safe_fetch") as guarded:
            with self.assertRaises(SafeFetchError) as caught:
                safe_fetch_httpx("https://example.com/", headers={})
            guarded.assert_not_called()
            self.assertEqual(caught.exception.code, "INVALID_POLICY")
            guarded.side_effect = SafeFetchError("TLS")
            with self.assertRaises(SafeFetchError) as caught:
                safe_fetch_httpx("https://example.com/")
            self.assertEqual(caught.exception.code, "TLS")

    def test_client_networking_is_not_used(self) -> None:
        guarded = Response(200, "OK", (), b"ok")
        with patch("safe_fetch_guard.adapters.httpx.safe_fetch", return_value=guarded), \
                patch("httpx.Client.send", side_effect=AssertionError("client dialed")) as send:
            self.assertEqual(safe_fetch_httpx("https://example.com/").content, b"ok")
            send.assert_not_called()
