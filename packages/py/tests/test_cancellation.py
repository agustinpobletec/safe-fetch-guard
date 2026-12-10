"""Cancellation and the deadline are observed while a socket stage is blocked."""

import selectors
import socket
import threading
import time
import unittest
from unittest.mock import patch

from http_fixture import loopback
from safe_fetch_guard._errors import SafeFetchError
from safe_fetch_guard._fetch import run_fetch
from safe_fetch_guard._transport import request_peer
from test_transport import target


def _never_ready(self: object, timeout: float | None = None) -> list[object]:
    time.sleep(timeout or 0)
    return []


class Cancellation(unittest.TestCase):
    expected = "ABORTED"
    # The caller signals after this delay; the total deadline is much later. Both delays leave
    # time to reach the stage under test, which each test then asserts.
    signal_after, timeout_ms = 0.5, 4000

    def run_cancelled(self, port: int, scheme: str = "http") -> None:
        signal = threading.Event()
        timer = threading.Timer(self.signal_after, signal.set)
        url = target(port, scheme=scheme).href
        timer.start()
        started = time.monotonic()
        try:
            with self.assertRaises(SafeFetchError) as caught:
                run_fetch(url, {"signal": signal, "timeout_ms": self.timeout_ms, "policy": {
                    "allowed_ports": {scheme: [port]},
                }}, lambda name: [("93.184.216.34", 4)],
                    lambda approved, _, config, remaining: request_peer(
                        approved, "127.0.0.1", config, remaining))
        finally:
            timer.cancel()
        self.assertEqual(caught.exception.code, self.expected)
        self.assertLess(time.monotonic() - started, 2)

    def stalled(self, prefix: bytes, scheme: str = "http") -> None:
        closed = threading.Event()
        received = bytearray()

        def stall(connection: socket.socket) -> None:
            connection.sendall(prefix)
            try:
                while data := connection.recv(4096):
                    received.extend(data)
            except ConnectionError:
                pass
            closed.set()

        if scheme == "http":
            requests: list[bytes] = []
            with loopback([stall], requests) as port:
                self.run_cancelled(port)
                self.assertTrue(closed.wait(2), "client socket was left open")
            self.assertTrue(requests[0].endswith(b"\r\n\r\n"), "the request was not sent")
            return
        # A silent TLS peer never sends a request terminator, so serve it by hand.
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            listener.settimeout(4)

            def serve() -> None:
                connection, _ = listener.accept()
                with connection:
                    connection.settimeout(3)
                    stall(connection)

            worker = threading.Thread(target=serve, daemon=True)
            worker.start()
            self.run_cancelled(listener.getsockname()[1], scheme)
            self.assertTrue(closed.wait(2), "client socket was left open")
            worker.join(5)
        # A TLS handshake record: without one the handshake never started.
        self.assertEqual(bytes(received[:2]), b"\x16\x03")

    def test_response_read(self) -> None:
        self.stalled(b"")
        self.stalled(b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\n\r\nab")

    def test_tls_handshake(self) -> None:
        self.stalled(b"", "https")

    def test_connect(self) -> None:
        # The dial itself is doubled: loopback cannot stall a connect.
        with patch("socket.socket.connect", side_effect=BlockingIOError) as connect, \
                patch.object(selectors.DefaultSelector, "select", _never_ready):
            self.run_cancelled(9)
        connect.assert_called_once()

    def test_send(self) -> None:
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            real = selectors.DefaultSelector.select
            blocked = threading.Event()

            def select(self: selectors.BaseSelector, timeout: float | None = None) -> object:
                return _never_ready(self, timeout) if blocked.is_set() else real(self, timeout)

            def send(self: socket.socket, data: bytes) -> int:
                blocked.set()
                raise BlockingIOError

            with patch("socket.socket.send", send), \
                    patch.object(selectors.DefaultSelector, "select", select):
                self.run_cancelled(listener.getsockname()[1])
            self.assertTrue(blocked.is_set(), "the send stage was never reached")


class Deadline(Cancellation):
    """The same blocked stages, ended by the total deadline instead of the caller."""

    expected = "TIMEOUT"
    signal_after, timeout_ms = 30.0, 500


if __name__ == "__main__":
    unittest.main()
