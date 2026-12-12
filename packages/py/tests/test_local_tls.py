"""Exercise the private transport against a real, local TLS endpoint."""

import socket
import ssl
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from safe_fetch_guard._errors import SafeFetchError
from safe_fetch_guard._options import snapshot_options
from safe_fetch_guard._transport import Response, request_peer
from safe_fetch_guard._url import ValidatedUrl

CERTS = Path(__file__).resolve().parents[3] / "packages/ts/test/certs"


class LocalTLS(unittest.TestCase):
    def exchange(self, hostname: str, trust: bool,
                 names: list | None = None) -> tuple[Response | str, list, bytes]:
        server_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        server_context.load_cert_chain(CERTS / "loopback.crt", CERTS / "loopback.key.pem")
        names = [] if names is None else names
        server_context.set_servername_callback(lambda sock, name, ctx: names.append(name))
        client_context = ssl.create_default_context(cafile=str(CERTS / "loopback.crt") if trust else None)
        received = bytearray()
        server_errors: list[BaseException] = []
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            listener.settimeout(4)
            port = listener.getsockname()[1]

            def serve() -> None:
                try:
                    conn, _ = listener.accept()
                    with conn:
                        conn.settimeout(3)
                        with server_context.wrap_socket(conn, server_side=True) as secured:
                            while b"\r\n\r\n" not in received:
                                data = secured.recv(4096)
                                if not data:
                                    return
                                received.extend(data)
                            secured.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok")
                except BaseException as error:
                    server_errors.append(error)

            worker = threading.Thread(target=serve, daemon=True)
            worker.start()
            try:
                target = ValidatedUrl(f"https://{hostname}:{port}/check", "https", hostname,
                                      port, "ipv4" if hostname == "127.0.0.1" else "dns")
                with patch("ssl.create_default_context", return_value=client_context):
                    response = request_peer(target, "127.0.0.1", snapshot_options({}), lambda: 3.0)
            finally:
                worker.join(5)
                self.assertFalse(worker.is_alive(), "TLS server did not stop")
                expected_rejection = not trust or hostname == "wrong.example"
                expected_peer_errors = (ssl.SSLError, ConnectionResetError,
                                        ConnectionAbortedError, BrokenPipeError)
                if expected_rejection:
                    self.assertEqual(len(server_errors), 1, repr(server_errors))
                    self.assertIsInstance(server_errors[0], expected_peer_errors)
                else:
                    self.assertEqual(server_errors, [])
        return response, names, bytes(received)

    def test_dns_identity_and_literal_san(self) -> None:
        for host, expected in (("fixture.example", "fixture.example"), ("127.0.0.1", None)):
            with self.subTest(host=host):
                response, names, request = self.exchange(host, True)
                self.assertIsInstance(response, Response)
                self.assertEqual(response.body, b"ok")
                self.assertEqual(response.headers, ())
                self.assertEqual(names, [expected])
                self.assertIn(f"Host: {host}:".encode(), request)
                self.assertIn(b"Accept-Encoding: gzip, deflate\r\n", request)

    def test_identity_and_trust_fail_closed(self) -> None:
        for host, trust in (("wrong.example", True), ("fixture.example", False)):
            names: list[str | None] = []
            with self.subTest(host=host):
                with self.assertRaises(SafeFetchError) as caught:
                    self.exchange(host, trust, names)
                self.assertEqual(caught.exception.code, "TLS")
                # The handshake reached the server, and the certificate is why it failed.
                self.assertEqual(names, [host])
                self.assertIsInstance(caught.exception.__context__,
                                      ssl.SSLCertVerificationError)
