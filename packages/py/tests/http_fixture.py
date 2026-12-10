"""Deterministic loopback HTTP fixtures for the private transport tests."""

from contextlib import contextmanager
from collections.abc import Callable, Iterator
import socket
import threading


Response = bytes | Callable[[socket.socket], None]


@contextmanager
def loopback(responses: list[Response], requests: list[bytes] | None = None) -> Iterator[int]:
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen()
    listener.settimeout(5)
    port = listener.getsockname()[1]

    def serve() -> None:
        try:
            for response in responses:
                connection, _ = listener.accept()
                with connection:
                    connection.settimeout(3)
                    received = bytearray()
                    while b"\r\n\r\n" not in received:
                        chunk = connection.recv(4096)
                        if not chunk:
                            break
                        received.extend(chunk)
                    if requests is not None:
                        requests.append(bytes(received))
                    if callable(response):
                        response(connection)
                    else:
                        connection.sendall(response)
        except OSError:
            return

    worker = threading.Thread(target=serve, daemon=True)
    worker.start()
    try:
        yield port
    finally:
        listener.close()
        worker.join(5)
