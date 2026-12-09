from threading import Event
import unittest

from safe_fetch_guard._fetch import run_fetch
from safe_fetch_guard._errors import SafeFetchError


class FetchTests(unittest.TestCase):
    def test_mixed_before_request(self):
        with self.assertRaises(SafeFetchError) as error:
            run_fetch("https://fixture.example", {}, lambda name: [("8.8.8.8",4),("127.0.0.1",4)],
                      lambda *args: self.fail("dialed"))
        self.assertEqual(error.exception.code, "ADDRESS")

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
        def lookup(name):
            release.wait(1)
            return [("8.8.8.8", 4)]
        try:
            with self.assertRaises(SafeFetchError) as error:
                run_fetch("https://fixture.example", {"timeout_ms":10}, lookup,
                          lambda *args: self.fail("dialed"))
            self.assertEqual(error.exception.code, "TIMEOUT")
        finally:
            release.set()
