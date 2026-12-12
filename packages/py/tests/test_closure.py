"""Phase 6 closure: the public entry points against the real transport.

Only name resolution and the destination of the socket connection are replaced, so that a
public address chosen by the policy is served by a loopback peer. Everything else is real.
"""

import socket
import ssl
import threading
import unittest
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from http_fixture import loopback
from safe_fetch_guard import SafeFetchError, _transport, safe_fetch
from safe_fetch_guard._fetch import run_fetch
from safe_fetch_guard.adapters.httpx import safe_fetch_httpx
from safe_fetch_guard.adapters.requests import safe_fetch_requests

CERTS = Path(__file__).resolve().parents[3] / "packages/ts/test/certs"
REAL_CONNECT = _transport._connect
REAL_REQUEST_PEER = _transport.request_peer
REAL_SOCKET_CONNECT = socket.socket.connect
OK = b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok"
PUBLIC = "93.184.216.34"
ENTRY_POINTS: tuple[tuple[str, Callable[..., object]], ...] = (
    ("core", safe_fetch), ("requests", safe_fetch_requests), ("httpx", safe_fetch_httpx))


def body(response: object) -> bytes:
    return getattr(response, "content", None) or getattr(response, "body", None) or b""


def redirect(location: str) -> bytes:
    return b"HTTP/1.1 302 F\r\nLocation: %s\r\nContent-Length: 0\r\n\r\n" % location.encode()


class Network:
    """Answers lookups from a table and records every address the transport dials."""

    def __init__(self, port: int, answers: dict[str, str]) -> None:
        self.port = port
        self.answers = answers
        self.lookups: list[str] = []
        self.dials: list[tuple[str, int]] = []
        self.resolutions: list[object] = []

    def lookup(self, name: str) -> list[tuple[str, int]]:
        self.lookups.append(name)
        return [(self.answers[name.rstrip(".")], 4)]

    def connect(self, sock: socket.socket, address: tuple[str, int],
                remaining: Callable[[], float]) -> None:
        self.dials.append(address)
        REAL_CONNECT(sock, ("127.0.0.1", self.port), remaining)

    def resolve(self, *arguments: object, **_: object) -> None:
        self.resolutions.append(arguments)
        raise OSError("name resolution inside the transport")


@contextmanager
def routed(port: int, **answers: str) -> Iterator[Network]:
    network = Network(port, {f"{name}.example": address for name, address in answers.items()})
    escaped: list[tuple[str, int]] = []

    def loopback_only(sock: socket.socket, address: tuple[str, int]) -> None:
        if not address[0].startswith("127."):
            escaped.append(address)
            raise AssertionError(f"non-loopback connect to {address[0]}")
        REAL_SOCKET_CONNECT(sock, address)

    with patch("safe_fetch_guard._fetch.native_lookup", network.lookup), \
            patch("safe_fetch_guard._transport._connect", network.connect), \
            patch("socket.socket.connect", loopback_only), \
            patch("socket.getaddrinfo", network.resolve), \
            patch("socket.gethostbyname", network.resolve):
        try:
            yield network
        finally:
            if escaped:
                raise AssertionError(f"off-loopback connect attempted: {escaped!r}")


class EntryPoints(unittest.TestCase):
    def code(self, entry: Callable[..., object], url: str, **options: object) -> str:
        with self.assertRaises(SafeFetchError) as caught:
            entry(url, **options)
        return caught.exception.code

    def test_the_validated_address_is_the_one_dialed(self) -> None:
        for name, entry in ENTRY_POINTS:
            requests: list[bytes] = []
            with self.subTest(name), loopback([OK], requests) as port, \
                    routed(port, a=PUBLIC) as network:
                self.assertEqual(body(entry("http://a.example/p?q=1")), b"ok")
                self.assertEqual(network.lookups, ["a.example."])
                self.assertEqual(network.dials, [(PUBLIC, 80)])
                self.assertEqual(network.resolutions, [])
                self.assertTrue(requests[0].startswith(b"GET /p?q=1 HTTP/1.1\r\n"), requests[0])
                self.assertIn(b"\r\nHost: a.example\r\n", requests[0])

    def test_caller_options_reach_the_transport(self) -> None:
        aborted = threading.Event()
        aborted.set()
        for name, entry in ENTRY_POINTS:
            with self.subTest(name), loopback([OK]) as port, routed(port, a=PUBLIC) as network:
                url = "http://a.example/"
                self.assertEqual(
                    self.code(entry, url, policy={"denylist": {"hosts": ["a.example"]}}), "HOST")
                self.assertEqual(self.code(entry, url, signal=aborted), "ABORTED")
                self.assertEqual(network.dials, [])
                self.assertEqual(self.code(entry, url, max_response_bytes=1), "RESPONSE_LIMIT")
            requests: list[bytes] = []
            head = b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\n"
            with self.subTest(f"{name} method"), loopback([head], requests) as port, \
                    routed(port, a=PUBLIC):
                entry("http://a.example/", method="HEAD")
                self.assertTrue(requests[0].startswith(b"HEAD / "), requests[0])
            with self.subTest(f"{name} redirects"), loopback([redirect("/b")]) as port, \
                    routed(port, a=PUBLIC):
                self.assertEqual(
                    self.code(entry, "http://a.example/", max_redirects=0), "REDIRECT_LIMIT")
            with self.subTest(f"{name} deadline"), loopback([lambda _: threading.Event().wait(1)]) \
                    as port, routed(port, a=PUBLIC):
                self.assertEqual(self.code(entry, "http://a.example/", timeout_ms=200), "TIMEOUT")

    def test_every_redirect_hop_is_revalidated(self) -> None:
        cases: tuple[tuple[str, str, dict[str, object]], ...] = (
            ("https://127.0.0.1/", "ADDRESS", {}),
            ("http://[::1]/", "ADDRESS", {}),
            ("http://private.example/", "ADDRESS", {}),
            ("file:///etc/passwd", "SCHEME", {}),
            ("http://b.example/", "HOST", {"policy": {"denylist": {"hosts": ["b.example"]}}}),
        )
        # The same targets two hops further on: a rule must not lapse after the first.
        deeper: tuple[tuple[str, str, dict[str, object]], ...] = (
            ("http://private.example/", "ADDRESS", {}),
            ("http://c.example/", "HOST", {"policy": {"denylist": {"hosts": ["c.example"]}}}),
        )
        for name, entry in ENTRY_POINTS:
            for location, expected, options in deeper:
                wires: list[bytes | Callable[[socket.socket], None]] = [
                    redirect("http://b.example/"), redirect("/again"), redirect(location)]
                with self.subTest(entry=name, third_hop=location), loopback(wires) as port, \
                        routed(port, a=PUBLIC, b="1.1.1.1", c="8.8.8.8",
                               private="127.0.0.1") as network:
                    self.assertEqual(self.code(entry, "http://a.example/", **options), expected)
                    self.assertEqual(network.dials, [(PUBLIC, 80), ("1.1.1.1", 80),
                                                     ("1.1.1.1", 80)])
        for name, entry in ENTRY_POINTS:
            for location, expected, options in cases:
                with self.subTest(entry=name, location=location), \
                        loopback([redirect(location)]) as port, \
                        routed(port, a=PUBLIC, b="1.1.1.1", private="127.0.0.1") as network:
                    self.assertEqual(
                        self.code(entry, "http://a.example/", **options), expected)
                    self.assertEqual(network.dials, [(PUBLIC, 80)])

    def test_each_hop_is_resolved_and_pinned_again(self) -> None:
        for name, entry in ENTRY_POINTS:
            requests: list[bytes] = []
            with self.subTest(name), \
                    loopback([redirect("http://b.example/x"), OK], requests) as port, \
                    routed(port, a=PUBLIC, b="1.1.1.1") as network:
                self.assertEqual(body(entry("http://a.example/")), b"ok")
                self.assertEqual(network.lookups, ["a.example.", "b.example."])
                self.assertEqual(network.dials, [(PUBLIC, 80), ("1.1.1.1", 80)])
                self.assertTrue(requests[1].startswith(b"GET /x HTTP/1.1\r\n"), requests[1])
                self.assertIn(b"\r\nHost: b.example\r\n", requests[1])

    def test_proxy_variables_are_ignored(self) -> None:
        proxy = "http://127.0.0.2:9"
        names = ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY")
        environment = {name: proxy for name in (*names, *(n.lower() for n in names))}
        # An exclusion list inherited from the machine could hide a honoured proxy.
        environment.update(NO_PROXY="", no_proxy="")
        for name, entry in ENTRY_POINTS:
            requests: list[bytes] = []
            with self.subTest(name), patch.dict("os.environ", environment), \
                    loopback([OK], requests) as port, routed(port, a=PUBLIC) as network:
                entry("http://a.example/")
                self.assertEqual(network.dials, [(PUBLIC, 80)])
                self.assertTrue(requests[0].startswith(b"GET / HTTP/1.1\r\n"), requests[0])

    def test_non_empty_headers_are_rejected_before_any_lookup(self) -> None:
        for name, entry in ENTRY_POINTS:
            for options in ({"headers": {"Authorization": "x"}}, {"verify": False},
                            {"proxies": {"http": "http://127.0.0.2"}}):
                with self.subTest(entry=name, options=options), routed(9, a=PUBLIC) as network:
                    self.assertEqual(
                        self.code(entry, "http://a.example/", **options), "INVALID_POLICY")
                    self.assertEqual((network.lookups, network.dials), ([], []))


class EntryPointsTLS(unittest.TestCase):
    def exchange(self, entry: Callable[..., object], url: str, names: list[str | None],
                 causes: list[type], trust: bool = True) -> object:
        server_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        server_context.load_cert_chain(CERTS / "loopback.crt", CERTS / "loopback.key.pem")
        server_context.set_servername_callback(lambda sock, name, ctx: names.append(name))
        client_context = ssl.create_default_context(
            cafile=str(CERTS / "loopback.crt") if trust else None)
        server_errors: list[BaseException] = []

        def respond(connection: socket.socket) -> None:
            with server_context.wrap_socket(connection, server_side=True) as secured:
                received = bytearray()
                while b"\r\n\r\n" not in received:
                    chunk = secured.recv(4096)
                    if not chunk:
                        return
                    received.extend(chunk)
                secured.sendall(OK)

        def request_peer(*arguments: object) -> object:
            try:
                return REAL_REQUEST_PEER(*arguments)  # type: ignore[arg-type]
            except SafeFetchError as error:
                # Public errors are redacted; only here is the failure behind one visible.
                causes.append(type(error.__context__))
                raise

        listener = socket.socket()
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        listener.settimeout(5)

        def serve() -> None:
            try:
                connection, _ = listener.accept()
                with connection:
                    connection.settimeout(3)
                    respond(connection)
            except BaseException as error:
                server_errors.append(error)

        worker = threading.Thread(target=serve, daemon=True)
        worker.start()
        try:
            with routed(listener.getsockname()[1], fixture=PUBLIC, wrong=PUBLIC) as network, \
                    patch.dict("os.environ", {"HTTPS_PROXY": "http://127.0.0.2:9",
                                              "https_proxy": "http://127.0.0.2:9",
                                              "NO_PROXY": "", "no_proxy": ""}), \
                    patch("ssl.create_default_context", return_value=client_context), \
                    patch("safe_fetch_guard._transport.request_peer", request_peer):
                try:
                    return entry(url)
                finally:
                    host = url.split("/")[2]
                    expected = host if host[0].isdigit() else PUBLIC
                    self.assertEqual((network.dials, network.resolutions), ([(expected, 443)], []))
        finally:
            worker.join(5)
            listener.close()
            self.assertFalse(worker.is_alive(), "TLS server did not stop")
            expected_rejection = not trust or url.split("/")[2] != "fixture.example"
            expected_peer_errors = (ssl.SSLError, ConnectionResetError,
                                    ConnectionAbortedError, BrokenPipeError)
            if expected_rejection:
                self.assertEqual(len(server_errors), 1, repr(server_errors))
                self.assertIsInstance(server_errors[0], expected_peer_errors)
            else:
                self.assertEqual(server_errors, [])

    def test_identity_and_trust_hold_through_every_entry_point(self) -> None:
        for name, entry in ENTRY_POINTS:
            with self.subTest(entry=name):
                names: list[str | None] = []
                causes: list[type] = []
                response = self.exchange(entry, "https://fixture.example/", names, causes)
                self.assertEqual((body(response), names, causes),
                                 (b"ok", ["fixture.example"], []))
            for url, sni, trust in (
                    ("https://wrong.example/", "wrong.example", True),
                    ("https://fixture.example/", "fixture.example", False),
                    # An address that the certificate does not name; no SNI for a literal.
                    ("https://8.8.8.8/", None, True)):
                with self.subTest(entry=name, url=url, trust=trust):
                    names, causes = [], []
                    with self.assertRaises(SafeFetchError) as caught:
                        self.exchange(entry, url, names, causes, trust)
                    self.assertEqual(caught.exception.code, "TLS")
                    # The handshake reached the server, and failed on the certificate.
                    self.assertEqual((names, causes),
                                     ([sni], [ssl.SSLCertVerificationError]))


class CoreBoundaries(unittest.TestCase):
    def test_refused_heads_are_not_just_skipped(self) -> None:
        # A valid response follows each refused head, so ignoring the head would succeed.
        chunked = (b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\nContent-Length: 2\r\n\r\n"
                   b"2\r\nok\r\n0\r\n\r\n")
        for wire in (b"HTTP/1.1 101 S\r\n\r\n" + OK, chunked):
            received = bytearray()
            with self.subTest(wire=wire[:20]), loopback([wire], strict=True) as port, \
                    routed(port, a=PUBLIC):
                real_recv = socket.socket.recv

                def capture(sock: socket.socket, size: int, *args: object,
                            **kwargs: object) -> bytes:
                    data = real_recv(sock, size, *args, **kwargs)  # type: ignore[arg-type]
                    try:
                        peer_port = sock.getpeername()[1]
                        local_port = sock.getsockname()[1]
                    except OSError:
                        return data
                    if peer_port == port and local_port != port:
                        received.extend(data)
                    return data

                with patch("socket.socket.recv", new=capture):
                    with self.assertRaises(SafeFetchError) as caught:
                        safe_fetch("http://a.example/")
                self.assertEqual(caught.exception.code, "RESPONSE_PROTOCOL")
                rejected_head = wire.split(b"\r\n\r\n", 1)[0] + b"\r\n\r\n"
                self.assertIn(rejected_head, received)

    def test_hop_by_hop_headers_are_removed(self) -> None:
        names = ("connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te",
                 "trailer", "upgrade")
        chunked = b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n0\r\n\r\n"
        with loopback([chunked]) as port, routed(port, a=PUBLIC):
            self.assertEqual(safe_fetch("http://a.example/").headers, ())
        fields = b"".join(name.encode() + b": x\r\n" for name in names)
        wire = b"HTTP/1.1 200 OK\r\n" + fields + b"X-Kept: 1\r\nContent-Length: 0\r\n\r\n"
        with loopback([wire]) as port, routed(port, a=PUBLIC):
            response = safe_fetch("http://a.example/")
        self.assertEqual(response.headers, (("x-kept", "1"),))

    def test_nothing_is_dialed_after_the_deadline_expires_in_dns(self) -> None:
        release = threading.Event()
        dialed: list[str] = []

        entered: list[str] = []

        def lookup(name: str) -> list[tuple[str, int]]:
            entered.append(name)
            release.wait(2)
            return [(PUBLIC, 4)]

        with self.assertRaises(SafeFetchError) as caught:
            run_fetch("http://a.example/", {"timeout_ms": 200}, lookup,
                      lambda target, peer, config, remaining: dialed.append(peer) or "")
        release.set()
        self.assertEqual((caught.exception.code, entered, dialed), ("TIMEOUT", ["a.example."], []))


if __name__ == "__main__":
    unittest.main()
