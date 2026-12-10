from threading import Event
import unittest
from unittest.mock import patch

from safe_fetch_guard._fetch import run_fetch, safe_fetch
from safe_fetch_guard._errors import SafeFetchError


class FetchTests(unittest.TestCase):
    def test_mixed_before_request(self):
        with self.assertRaises(SafeFetchError) as error:
            run_fetch("https://fixture.example", {}, lambda name: [("8.8.8.8",4),("127.0.0.1",4)],
                      lambda *args: self.fail("dialed"))
        self.assertEqual(error.exception.code, "ADDRESS")

    def test_unexpected_failures_are_wrapped(self):
        def exhausted(**kwargs):
            raise RuntimeError("SECRET can't start new thread")
        def public(name):
            return [("8.8.8.8", 4)]
        def run(options, request):
            with self.assertRaises(SafeFetchError) as error:
                run_fetch("https://fixture.example", options, public, request)
            self.assertIsNone(error.exception.__context__)
            return error.exception.code
        with patch("safe_fetch_guard._resolver.Thread") as thread, \
                patch("safe_fetch_guard._resolver._slots") as slots:
            slots.acquire.return_value = True
            thread.return_value.start.side_effect = exhausted
            dialed = []
            self.assertEqual(run({}, lambda *args: dialed.append(args)), "CONNECTION")
            thread.return_value.start.assert_called_once_with()
            slots.release.assert_called_once_with()
            self.assertEqual(dialed, [])
        self.assertEqual(run({}, lambda *args: exhausted()), "CONNECTION")
        # Cancellation takes precedence over the unexpected failure.
        signal = Event()
        def cancel(**kwargs):
            signal.set()
            raise RuntimeError("SECRET")
        with patch("safe_fetch_guard._resolver.Thread", cancel):
            self.assertEqual(run({"signal": signal}, lambda *args: ""), "ABORTED")

    def test_cancellation_precedes_a_transport_error(self):
        signal = Event()
        def request(*args):
            signal.set()
            raise SafeFetchError("RESPONSE_PROTOCOL")
        with self.assertRaises(SafeFetchError) as error:
            run_fetch("https://fixture.example", {"signal": signal},
                      lambda name: [("8.8.8.8", 4)], request)
        self.assertEqual(error.exception.code, "ABORTED")

    def test_downgrade(self):
        names = []
        def lookup(name):
            names.append(name)
            return [("8.8.8.8", 4)]
        with self.assertRaises(SafeFetchError) as error:
            run_fetch("https://fixture.example", {}, lookup, lambda *args: "http://other.example")
        self.assertEqual(error.exception.code, "REDIRECT")
        self.assertEqual(names, ["fixture.example."])

    def test_late_dns(self):
        release = Event()
        entered, dialed = [], []
        def lookup(name):
            entered.append(name)
            release.wait(1)
            return [("8.8.8.8", 4)]
        def request(*args):
            dialed.append(args)
            return ""
        try:
            with self.assertRaises(SafeFetchError) as error:
                run_fetch("https://fixture.example", {"timeout_ms":200}, lookup, request)
            self.assertEqual(error.exception.code, "TIMEOUT")
            # A failing double would be reported as TIMEOUT too, so record the calls.
            self.assertEqual((entered, dialed), (["fixture.example."], []))
        finally:
            release.set()

    def test_redirect_resolution(self):
        from safe_fetch_guard._fetch import _redirect
        from safe_fetch_guard._url import validate_url
        base = validate_url("https://example.com/a/b?q")
        for location, expected in (
            ("c", "https://example.com/a/c"), ("#f", "https://example.com/a/b?q#f"),
            ("?new", "https://example.com/a/b?new"), ("/", "https://example.com/"),
            ("//new.example", "https://new.example"),
        ):
            self.assertEqual(_redirect(location, base), expected)
        for location in ("", "a b", "a\\b", "a\tb", "\ufeff"):
            with self.subTest(location=location), self.assertRaises(SafeFetchError) as caught:
                _redirect(location, base)
            self.assertEqual(caught.exception.code, "INVALID_URL")

    def test_successful_redirect_revalidates_and_relooks_up(self):
        from safe_fetch_guard._transport import Response
        names = []
        requests = []

        def lookup(name):
            names.append(name)
            return [("8.8.8.8", 4)]

        def request(target, peer, config, remaining):
            requests.append((target.href, peer))
            if len(requests) == 1:
                return "/next"
            return Response(200, "OK", (), b"done")

        result = run_fetch("https://example.com/a", {}, lookup, request)
        self.assertEqual(result.body, b"done")
        self.assertEqual(result.url, "https://example.com/next")
        self.assertEqual(names, ["example.com.", "example.com."])
        self.assertEqual(requests, [("https://example.com/a", "8.8.8.8"),
                                    ("https://example.com/next", "8.8.8.8")])

    def test_no_implicit_resolution_or_retry_after_error(self):
        from safe_fetch_guard._transport import Response
        response = Response(200, "OK", (), b"")
        looked_up = []
        def no_lookup(name):
            looked_up.append(name)
            return [("8.8.8.8", 4)]
        result = run_fetch("https://8.8.8.8", {}, no_lookup, lambda *args: response)
        self.assertEqual((result.status, result.body), (response.status, response.body))
        self.assertEqual(result.url, "https://8.8.8.8/")
        self.assertEqual(looked_up, [])
        for exception, code in ((ValueError("sensitive"), "CONNECTION"), (SafeFetchError("TLS"), "TLS")):
            calls = []
            def request(target, peer, config, remaining):
                calls.append(peer)
                raise exception
            with self.assertRaises(SafeFetchError) as error:
                run_fetch("https://example.com", {}, lambda n: [("8.8.8.8",4),("1.1.1.1",4)], request)
            self.assertEqual(error.exception.code, code)
            self.assertNotIn("sensitive", str(error.exception))
            self.assertEqual(calls, ["8.8.8.8"])

    def test_filtered_fallback(self):
        from safe_fetch_guard._transport import DialFailure, Response
        calls = []
        def request(target, peer, config, remaining):
            calls.append(peer)
            if len(calls) == 1:
                raise DialFailure()
            return Response(200, "OK", (), b"ok")
        answers = [("127.0.0.1",4),("8.8.8.8",4),("8.8.8.8",4),("2606:4700::1",6)]
        result = run_fetch("http://example.com", {"policy":{"mixed_dns_answers":"filter"}},
                           lambda n: answers, request)
        self.assertEqual(result.body, b"ok")
        self.assertEqual(calls, ["8.8.8.8", "2606:4700::1"])

    def test_malformed_dns(self):
        for answers in ([], [None], [("abc",4)], [("1.1.1.1",6)], [("a%0",6)], [(1,4)], [("a",3)]):
            with self.subTest(answers=answers), self.assertRaises(SafeFetchError) as error:
                run_fetch("https://example.com", {}, lambda _: answers, lambda *args: self.fail())
            self.assertEqual(error.exception.code, "DNS")
        def failed_lookup(name):
            raise OSError(name)
        with self.assertRaises(SafeFetchError) as error:
            run_fetch("https://example.com", {}, failed_lookup, lambda *args: self.fail())
        self.assertEqual(error.exception.code, "DNS")

    def test_stop_reasons(self):
        from safe_fetch_guard._transport import DialFailure
        def refused(*args):
            raise DialFailure()
        for opts, request, expected in (
            ({}, refused, "CONNECTION"), ({}, lambda *args: "", "REDIRECT"),
            ({"max_redirects":0}, lambda *args: "/x", "REDIRECT_LIMIT"),
        ):
            with self.assertRaises(SafeFetchError) as error:
                run_fetch("http://1.1.1.1", opts, lambda _: [], request)
            self.assertEqual(error.exception.code, expected)
        signal = Event()
        signal.set()
        calls = []
        with self.assertRaises(SafeFetchError) as error:
            run_fetch("http://example.com", {"signal":signal},
                      lambda _: calls.append("lookup"), lambda *args: calls.append("dial"))
        self.assertEqual(error.exception.code, "ABORTED")
        self.assertEqual(calls, [])

    def test_public_safe_fetch_uses_native_seams(self):
        from safe_fetch_guard._transport import Response
        response = Response(200, "OK", (), b"ok")
        with patch("safe_fetch_guard._fetch.native_lookup",
                   return_value=[("8.8.8.8", 4)]), \
                patch("safe_fetch_guard._transport.request_peer", return_value=response):
            result = safe_fetch("https://example.com/")
        self.assertEqual((result.status, result.body, result.url),
                         (200, b"ok", "https://example.com/"))
