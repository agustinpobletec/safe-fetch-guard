import unittest
from unittest.mock import patch

from safe_fetch_guard._errors import SafeFetchError
from safe_fetch_guard._transport import Response
from safe_fetch_guard.adapters.requests import safe_fetch_requests


class RequestsAdapterTests(unittest.TestCase):
    def test_native_response(self) -> None:
        guarded = Response(201, "Created", (("Content-Type", "application/json"),),
                           b'{"ok": 1}', "https://example.com/final")
        with patch("safe_fetch_guard.adapters.requests.safe_fetch", return_value=guarded):
            response = safe_fetch_requests("https://example.com/a?b=1")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.reason, "Created")
        self.assertEqual(response.headers["content-type"], "application/json")
        self.assertEqual(response.content, b'{"ok": 1}')
        self.assertEqual(response.json(), {"ok": 1})
        self.assertEqual(response.url, "https://example.com/final")
        self.assertEqual(response.request.method, "GET")

    def test_repeated_headers_are_combined(self) -> None:
        guarded = Response(200, "OK", (("set-cookie", "a=1"), ("vary", "A"),
                                       ("set-cookie", "b=2"), ("Vary", "B")), b"")
        with patch("safe_fetch_guard.adapters.requests.safe_fetch", return_value=guarded):
            response = safe_fetch_requests("https://example.com/")
        self.assertEqual(response.headers["set-cookie"], "a=1, b=2")
        self.assertEqual(response.headers["vary"], "A, B")

    def test_construction_failures_are_stable_errors(self) -> None:
        guarded = Response(200, "OK", (), b"", "https://*.example.com/SECRET")
        with patch("safe_fetch_guard.adapters.requests.safe_fetch", return_value=guarded), \
                self.assertRaises(SafeFetchError) as caught:
            safe_fetch_requests("https://example.com/")
        self.assertEqual(caught.exception.code, "RESPONSE_PROTOCOL")
        self.assertIsNone(caught.exception.__context__)

    def test_head_and_missing_body(self) -> None:
        guarded = Response(200, "OK", (), None)
        with patch("safe_fetch_guard.adapters.requests.safe_fetch", return_value=guarded):
            response = safe_fetch_requests("https://example.com/", method="HEAD")
        self.assertEqual(response.content, b"")
        self.assertEqual(response.request.method, "HEAD")

    def test_option_and_transport_errors_propagate(self) -> None:
        with patch("safe_fetch_guard.adapters.requests.safe_fetch") as guarded:
            with self.assertRaises(SafeFetchError) as caught:
                safe_fetch_requests("https://example.com/", headers={})
            guarded.assert_not_called()
            self.assertEqual(caught.exception.code, "INVALID_POLICY")
            guarded.side_effect = SafeFetchError("TLS")
            with self.assertRaises(SafeFetchError) as caught:
                safe_fetch_requests("https://example.com/")
            self.assertEqual(caught.exception.code, "TLS")

    def test_client_networking_is_not_used(self) -> None:
        guarded = Response(200, "OK", (), b"ok")
        with patch("safe_fetch_guard.adapters.requests.safe_fetch", return_value=guarded), \
                patch("requests.Session.send", side_effect=AssertionError("client dialed")) as send:
            self.assertEqual(safe_fetch_requests("https://example.com/").content, b"ok")
            send.assert_not_called()
