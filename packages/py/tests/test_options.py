import unittest
from threading import Event

from safe_fetch_guard._options import snapshot_options
from safe_fetch_guard._errors import SafeFetchError


class OptionTests(unittest.TestCase):
    def test_defaults(self) -> None:
        options = snapshot_options({})
        self.assertEqual((options.method, options.max_redirects, options.timeout_ms,
                          options.max_response_bytes), ("GET", 3, 5000, 1048576))
        self.assertIsNone(options.signal)

    def test_invalid(self) -> None:
        for options in [None, [], {"headers": None}, {"headers": {}}, {"proxy": "secret"},
                        {"method": "POST"}, {"timeout_ms": True}, {"max_redirects": 4},
                        {"timeout_ms": 0}, {"max_response_bytes": 67108865},
                        {"signal": None}, {"policy": {"x": object()}}]:
            with self.subTest(options=options), self.assertRaises(SafeFetchError) as caught:
                snapshot_options(options)
            self.assertEqual(caught.exception.code, "INVALID_POLICY")
            self.assertNotIn("secret", str(caught.exception))

    def test_snapshot(self) -> None:
        ports = [443]
        signal = Event()
        config = snapshot_options({"policy": {"allowed_ports": {"https": ports}}, "signal": signal,
                                   "method": "HEAD", "max_redirects": 0})
        ports.clear()
        self.assertEqual(config.policy, {"allowed_ports": {"https": [443]}})
        self.assertIs(config.signal, signal)
        self.assertEqual(config.method, "HEAD")
