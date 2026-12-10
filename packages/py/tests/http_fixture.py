"""Deterministic loopback HTTP fixtures for the private transport tests."""

from contextlib import contextmanager
from collections.abc import Callable, Iterator
import socket
import threading


Response = bytes | Callable[[socket.socket], None]
# How a client that has seen enough shows up while a response is being sent.
HANGUP = (BrokenPipeError, ConnectionAbortedError, ConnectionResetError)


@contextmanager
def loopback(responses: list[Response], requests: list[bytes] | None = None,
             strict: bool = False, expect_request: bool = True) -> Iterator[int]:
    """Serve one scripted response per connection.

    A server error only ends the script, since many tests provoke one. With strict, leaving the
    block normally also requires every response to have been served, with no error other than
    the client hanging up while one was being sent, and, unless expect_request is false, a
    complete request head on every connection. Without it a server that failed before
    answering looks like a peer that broke the protocol. It does not show how much of a
    response the client read.
    """
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen()
    listener.settimeout(5)
    port = listener.getsockname()[1]
    failures: list[BaseException] = []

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
                    if strict and expect_request and b"\r\n\r\n" not in received:
                        raise OSError("no complete request head was received")
                    if requests is not None:
                        requests.append(bytes(received))
                    if callable(response):
                        response(connection)
                    else:
                        try:
                            connection.sendall(response)
                        except HANGUP:
                            if not strict:
                                raise
        except BaseException as error:
            failures.append(error)
            if not isinstance(error, OSError):
                raise

    worker = threading.Thread(target=serve, daemon=True)
    worker.start()
    try:
        yield port
        if strict:
            # Before the listener closes: on Linux that does not wake a blocked accept().
            worker.join(10)
            if worker.is_alive() or failures:
                raise AssertionError(f"loopback script did not finish: {failures!r}")
    finally:
        listener.close()
        worker.join(5)
