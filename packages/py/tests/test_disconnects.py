"""Resets and early closes after the connection is usable are protocol errors."""

import gzip
import os
import socket
import ssl
import struct
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from http_fixture import loopback
from safe_fetch_guard._errors import SafeFetchError
from safe_fetch_guard._options import snapshot_options
from safe_fetch_guard._transport import Response, request_peer
from test_transport import fetch, target

OK = b"HTTP/1.1 200 OK\r\n"
CERTS = Path(__file__).resolve().parents[3] / "packages/ts/test/certs"


# struct linger is two u_short members on Windows and two int members elsewhere.
LINGER = "hh" if os.name == "nt" else "ii"


def reset(connection: socket.socket, armed: list[bool]) -> None:
    """Close with a reset and record that it was armed: a plain close is not the same case."""
    # Let the client read what was sent before the reset discards it.
    time.sleep(0.1)
    connection.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack(LINGER, 1, 0))
    option = connection.getsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.calcsize(LINGER))
    enabled, seconds = struct.unpack(LINGER, option)
    armed.append(bool(enabled) and seconds == 0)
    connection.close()


class Disconnects(unittest.TestCase):
    def assert_code(self, code: str, port: int, **options: object) -> None:
        with self.assertRaises(SafeFetchError) as caught:
            fetch(port, **options)
        self.assertEqual(caught.exception.code, code)

    def test_reset_is_a_protocol_error(self) -> None:
        for prefix in (b"", OK, OK + b"Content-Length: 5\r\n\r\nab", OK + b"\r\nab",
                       OK + b"Transfer-Encoding: chunked\r\n\r\n2\r\nab\r\n"):
            armed: list[bool] = []

            def respond(connection: socket.socket, wire: bytes = prefix,
                        state: list[bool] = armed) -> None:
                connection.sendall(wire)
                reset(connection, state)

            with self.subTest(prefix=prefix):
                with loopback([respond]) as port:
                    self.assert_code("RESPONSE_PROTOCOL", port)
                self.assertEqual(armed, [True])

    def test_send_failure_is_a_protocol_error(self) -> None:
        # The peer answers correctly, so only the injected failure can produce the error.
        # Strict: a peer left waiting for the request would give up and cause the same code.
        with loopback([OK + b"Content-Length: 0\r\n\r\n"], strict=True,
                      expect_request=False) as port, \
                patch("socket.socket.send", side_effect=ConnectionResetError) as send:
            self.assert_code("RESPONSE_PROTOCOL", port)
        send.assert_called()

    def test_205_gets_the_coding_and_limit_checks(self) -> None:
        packed = gzip.compress(b"hello")
        bomb = gzip.compress(b"a" * 2000)
        head = b"HTTP/1.1 205 R\r\nContent-Encoding: gzip\r\nContent-Length: %d\r\n\r\n"
        for code, wire in (
            ("RESPONSE_ENCODING", head % 8 + b"not gzip"),
            ("RESPONSE_ENCODING", head % (len(packed) - 1) + packed[:-1]),
            ("RESPONSE_LIMIT", head % len(bomb) + bomb),
            ("RESPONSE_LIMIT", b"HTTP/1.1 205 R\r\nContent-Length: 1025\r\n\r\n" + b"a" * 1025),
            ("RESPONSE_PROTOCOL", head % 40 + b"not gzip"),
        ):
            with self.subTest(code=code, length=len(wire)), \
                    loopback([wire], strict=True) as port:
                self.assert_code(code, port)
        for wire in (head % len(packed) + packed, head % 0):
            with loopback([wire]) as port:
                response = fetch(port)
            assert isinstance(response, Response)
            self.assertEqual((response.status, response.body), (205, None))


class TLSDisconnects(unittest.TestCase):
    def exchange(self, abort: bool) -> Response | str:
        armed: list[bool] = []
        failures: list[BaseException] = []
        server_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        server_context.load_cert_chain(CERTS / "loopback.crt", CERTS / "loopback.key.pem")
        client_context = ssl.create_default_context(cafile=str(CERTS / "loopback.crt"))
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            listener.settimeout(4)
            port = listener.getsockname()[1]

            def peer() -> None:
                connection, _ = listener.accept()
                connection.settimeout(3)
                with server_context.wrap_socket(connection, server_side=True) as secured:
                    secured.recv(4096)
                    secured.sendall(OK + b"\r\nab")
                    if abort:
                        reset(secured, armed)
                        return
                    # A TCP close without close_notify.
                    secured.shutdown(socket.SHUT_WR)
                    time.sleep(0.3)

            def serve() -> None:
                # An assertion in this thread cannot fail the test, so report back.
                try:
                    peer()
                except BaseException as error:
                    failures.append(error)

            worker = threading.Thread(target=serve, daemon=True)
            worker.start()
            try:
                with patch("ssl.create_default_context", return_value=client_context):
                    return request_peer(
                        target(port, scheme="https"), "127.0.0.1", snapshot_options({}),
                        lambda: 3.0)
            finally:
                worker.join(5)
                self.assertEqual((failures, armed), ([], [True] if abort else []))

    def test_close_delimited_body(self) -> None:
        response = self.exchange(abort=False)
        assert isinstance(response, Response)
        self.assertEqual(response.body, b"ab")
        with self.assertRaises(SafeFetchError) as caught:
            self.exchange(abort=True)
        self.assertEqual(caught.exception.code, "RESPONSE_PROTOCOL")


if __name__ == "__main__":
    unittest.main()
