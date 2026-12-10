"""One direct HTTP/1.1 exchange with a previously approved numeric peer.

The response head and body are framed here rather than by http.client, which
accepts truncated and malformed messages that the TypeScript reference rejects.
"""

import errno
import itertools
import os
import re
import selectors
import socket
import ssl
import zlib
from collections.abc import Callable, Iterator
from contextlib import ExitStack
from dataclasses import dataclass
from typing import TypeVar
from urllib.parse import urlsplit

from ._errors import SafeFetchError
from ._options import RequestConfiguration
from ._url import ValidatedUrl

_T = TypeVar("_T")


@dataclass(frozen=True)
class Response:
    status: int
    reason: str
    headers: tuple[tuple[str, str], ...]
    body: bytes | None
    url: str = ""


class DialFailure(Exception):
    """Only raised before request transmission."""


def decode(chunks: Iterator[bytes], coding: str, limit: int) -> bytes:
    if coding not in ("gzip", "deflate", "identity"):
        raise SafeFetchError("RESPONSE_ENCODING")
    output = bytearray()
    decoder = zlib.decompressobj(31 if coding == "gzip" else 15)
    try:
        for chunk in chunks:
            if coding == "identity":
                if len(chunk) > limit - len(output):
                    raise SafeFetchError("RESPONSE_LIMIT")
                output.extend(chunk)
                continue
            while chunk:
                if decoder.eof:
                    if coding != "gzip":
                        raise zlib.error("surplus data")
                    decoder = zlib.decompressobj(31)
                output.extend(decoder.decompress(chunk, limit - len(output) + 1))
                if len(output) > limit:
                    raise SafeFetchError("RESPONSE_LIMIT")
                chunk = decoder.unused_data if decoder.eof else decoder.unconsumed_tail
        if coding != "identity" and not decoder.eof:
            raise zlib.error("incomplete stream")
    except zlib.error:
        pass
    else:
        return bytes(output)
    # A framing error outranks a corrupt coding, so finish reading the message,
    # up to the response limit.
    drained = 0
    for chunk in chunks:
        drained += len(chunk)
        if drained > limit:
            break
    raise SafeFetchError("RESPONSE_ENCODING")


# Byte limit for the response head (interim heads included), for each chunk-size
# line and for the trailer section.
_LIMIT = 16384
_OWS = " \t"
# The whitespace the reference trims from a Latin-1 header value.
_TRIMMED = _OWS + "\xa0"
_STATUS_LINE = re.compile(
    rb"HTTP/(?:0\.9|1\.0|1\.1|2\.0) ([0-9]{3})(?: ([\t\x20-\x7e\x80-\xff]*))?\r\n")
_FIELD_LINE = re.compile(rb"([!#$%&'*+\-.^_`|~0-9A-Za-z]+):([\t\x20-\x7e\x80-\xff]*)\r\n")
# The chunk extension grammar Node accepts: no whitespace around ";" or "=".
_TOKEN = rb"[!#$%&'*+\-.^_`|~0-9A-Za-z]+"
_QUOTED = rb'"(?:[\t \x21\x23-\x5b\x5d-\x7e\x80-\xff]|\\[\t\x20-\x7e\x80-\xff])*"'
_CHUNK_LINE = re.compile(
    rb"([0-9A-Fa-f]+)(?:;" + _TOKEN + rb"(?:=(?:" + _TOKEN + rb"|" + _QUOTED + rb")?)?)*\r\n")
_EXCLUDED = ("connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te",
             "trailer", "transfer-encoding", "upgrade", "content-length")


def _wait(sock: socket.socket, event: int, remaining: Callable[[], float]) -> None:
    """Block in short slices so that cancellation and the deadline are observed."""
    with selectors.DefaultSelector() as selector:
        selector.register(sock, event)
        while not selector.select(min(remaining(), 0.05)):
            pass


def _attempt(sock: socket.socket, operation: Callable[[], _T], blocked: int,
             remaining: Callable[[], float]) -> _T:
    """Run a non-blocking socket operation to completion."""
    while True:
        remaining()
        try:
            return operation()
        except ssl.SSLWantReadError:
            event = selectors.EVENT_READ
        except ssl.SSLWantWriteError:
            event = selectors.EVENT_WRITE
        except BlockingIOError:
            event = blocked
        _wait(sock, event, remaining)


def _connect(sock: socket.socket, address: tuple[str, int], remaining: Callable[[], float]) -> None:
    try:
        sock.connect(address)
    except BlockingIOError:
        _wait(sock, selectors.EVENT_WRITE, remaining)
        code = sock.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR)
        if code:
            raise OSError(code, os.strerror(code)) from None


class _Stream:
    """Buffered reads over the peer socket; nothing is framed implicitly."""

    def __init__(self, sock: socket.socket, remaining: Callable[[], float]) -> None:
        self.sock = sock
        self.remaining = remaining
        self.buffer = bytearray()

    def fill(self) -> bool:
        try:
            data = _attempt(self.sock, lambda: self.sock.recv(16384), selectors.EVENT_READ,
                            self.remaining)
        except ssl.SSLEOFError as error:
            # OpenSSL 3 names a bare TCP close; a reset carries no reason. Older
            # releases cannot tell them apart, so both end the stream there.
            if error.reason is None and ssl.OPENSSL_VERSION_INFO >= (3,):
                raise
            data = b""
        self.buffer.extend(data)
        return bool(data)

    def expect_nothing_more(self) -> None:
        """Reject bytes after the message that have already arrived, without waiting."""
        if not self.buffer:
            self.remaining()
            try:
                self.buffer.extend(self.sock.recv(1))
            except OSError:
                # Nothing pending (BlockingIOError, TLS want-read) or already closed.
                return
        if self.buffer:
            raise SafeFetchError("RESPONSE_PROTOCOL")

    def take(self, size: int) -> bytes:
        data = bytes(self.buffer[:size])
        del self.buffer[:size]
        return data

    def line(self, limit: int) -> bytes:
        """Return one line including its LF."""
        start = 0
        while (end := self.buffer.find(b"\n", start)) < 0:
            if len(self.buffer) > limit:
                raise SafeFetchError("RESPONSE_PROTOCOL")
            start = len(self.buffer)
            if not self.fill():
                raise SafeFetchError("RESPONSE_PROTOCOL")
        if end >= limit:
            raise SafeFetchError("RESPONSE_PROTOCOL")
        return self.take(end + 1)

    def exactly(self, size: int) -> Iterator[bytes]:
        while size:
            if not self.buffer and not self.fill():
                raise SafeFetchError("RESPONSE_PROTOCOL")
            data = self.take(min(size, 16384))
            size -= len(data)
            yield data

    def until_close(self) -> Iterator[bytes]:
        while self.buffer or self.fill():
            yield self.take(16384)


@dataclass(frozen=True)
class _Head:
    status: int
    reason: str
    fields: tuple[tuple[str, str], ...]

    def values(self, name: str) -> list[str]:
        return [value for key, value in self.fields if key == name]


def _fields(stream: _Stream, budget: int) -> tuple[list[tuple[str, str]], int]:
    """Read field lines up to the empty line, returning the unused byte budget."""
    fields: list[tuple[str, str]] = []
    while True:
        line = stream.line(budget)
        budget -= len(line)
        if line == b"\r\n":
            return fields, budget
        match = _FIELD_LINE.fullmatch(line)
        if match is None:
            raise SafeFetchError("RESPONSE_PROTOCOL")
        name = match[1].decode("ascii").lower()
        value = match[2].decode("latin-1").lstrip(_OWS)
        # A tab after the coding stops the reference parser from reading it as chunked.
        fields.append((name, value.rstrip(" " if name == "transfer-encoding" else _OWS)))


def _read_head(stream: _Stream) -> _Head:
    """Return the final response head, skipping interim ones."""
    budget = _LIMIT
    while True:
        line = stream.line(budget)
        budget -= len(line)
        if line == b"\r\n":
            continue
        match = _STATUS_LINE.fullmatch(line)
        if match is None:
            raise SafeFetchError("RESPONSE_PROTOCOL")
        status = int(match[1])
        if status == 101 or not 100 <= status <= 599:
            raise SafeFetchError("RESPONSE_PROTOCOL")
        fields, budget = _fields(stream, budget)
        head = _Head(status, (match[2] or b"").decode("latin-1"), tuple(fields))
        if status >= 200:
            return head
        _check_interim(line[:8], head)


def _check_interim(version: bytes, head: _Head) -> None:
    """An interim response must be well framed and leave the connection reusable."""
    # A coding the final body could not use is harmless on a response without one.
    if not head.values("transfer-encoding") or head.values("content-length"):
        _framing(head)
    options = {token.strip(_OWS).lower()
               for name in ("connection", "proxy-connection")
               for field in head.values(name) for token in field.split(",")}
    reusable = ("close" not in options) if version == b"HTTP/1.1" else ("keep-alive" in options)
    if not reusable:
        raise SafeFetchError("RESPONSE_PROTOCOL")


def _chunked(stream: _Stream) -> Iterator[bytes]:
    while True:
        match = _CHUNK_LINE.fullmatch(stream.line(_LIMIT))
        if match is None:
            raise SafeFetchError("RESPONSE_PROTOCOL")
        size = int(match[1], 16)
        if size >= 2**64:
            raise SafeFetchError("RESPONSE_PROTOCOL")
        if not size:
            break
        yield from stream.exactly(size)
        if b"".join(stream.exactly(2)) != b"\r\n":
            raise SafeFetchError("RESPONSE_PROTOCOL")
    trailers, _ = _fields(stream, _LIMIT)
    if any(name == "content-length" for name, _ in trailers):
        raise SafeFetchError("RESPONSE_PROTOCOL")


def _framed(stream: _Stream, length: int | None, chunked: bool) -> Iterator[bytes]:
    """Yield the whole message body, rejecting truncation and surplus bytes."""
    if chunked:
        yield from _chunked(stream)
    elif length is not None:
        yield from stream.exactly(length)
    else:
        yield from stream.until_close()
    stream.expect_nothing_more()


def _framing(head: _Head) -> tuple[int | None, bool]:
    """Return the declared length and whether the body is chunked."""
    lengths = head.values("content-length")
    transfer = head.values("transfer-encoding")
    if transfer:
        if lengths or [value.lower() for value in transfer] != ["chunked"]:
            raise SafeFetchError("RESPONSE_PROTOCOL")
        return None, True
    if not lengths:
        return None, False
    if len(lengths) > 1 or not (lengths[0].isascii() and lengths[0].isdecimal()):
        raise SafeFetchError("RESPONSE_PROTOCOL")
    digits = lengths[0].lstrip("0") or "0"
    if len(digits) > 18:
        raise SafeFetchError("RESPONSE_PROTOCOL")
    return int(digits), False


def _receive(stream: _Stream, config: RequestConfiguration) -> Response | str:
    head = _read_head(stream)
    length, chunked = _framing(head)
    if head.status in (301, 302, 303, 307, 308):
        locations = head.values("location")
        if len(locations) != 1 or not locations[0].strip(_TRIMMED):
            raise SafeFetchError("REDIRECT")
        return locations[0]
    codings = head.values("content-encoding") or ["identity"]
    coding = codings[0].lower()
    if len(codings) != 1 or coding not in ("gzip", "deflate", "identity"):
        raise SafeFetchError("RESPONSE_ENCODING")
    excluded = set(_EXCLUDED)
    for field in head.values("connection"):
        excluded.update(token.strip(_TRIMMED).lower() for token in field.split(","))
    if coding != "identity":
        excluded.add("content-encoding")
    headers = tuple((name, value) for name, value in head.fields if name not in excluded)
    body = None
    if config.method != "HEAD" and head.status not in (204, 304):
        chunks = _framed(stream, length, chunked)
        if head.status != 205:
            body = decode(chunks, coding, config.max_response_bytes)
        elif (first := next(chunks, None)) is not None:
            # No body is exposed, but any bytes get the same checks. None at all
            # is a normal 205, whatever coding it declares.
            decode(itertools.chain((first,), chunks), coding, config.max_response_bytes)
    else:
        stream.expect_nothing_more()
    return Response(head.status, head.reason, headers, body)


def request_peer(target: ValidatedUrl, peer: str, config: RequestConfiguration,
                 remaining: Callable[[], float]) -> Response | str:
    family = socket.AF_INET6 if ":" in peer else socket.AF_INET
    socket.inet_pton(family, peer)
    with ExitStack() as stack:
        sock = stack.enter_context(socket.socket(family, socket.SOCK_STREAM))
        sock.setblocking(False)
        remaining()
        try:
            _connect(sock, (peer, target.port), remaining)
        except OSError as error:
            remaining()
            if error.errno in (errno.ECONNREFUSED, errno.ECONNRESET, errno.EHOSTUNREACH,
                               errno.ENETUNREACH, errno.EADDRNOTAVAIL, errno.ETIMEDOUT):
                raise DialFailure() from None
            raise SafeFetchError("CONNECTION") from None
        if target.scheme == "https":
            context = ssl.create_default_context()
            try:
                tls = stack.enter_context(context.wrap_socket(
                    sock, server_hostname=target.hostname, do_handshake_on_connect=False,
                    suppress_ragged_eofs=False))
                _attempt(tls, tls.do_handshake, selectors.EVENT_READ, remaining)
            except (ssl.SSLError, OSError):
                remaining()
                raise SafeFetchError("TLS") from None
            sock = tls
        url = urlsplit(target.href)
        path = url.path or "/"
        if url.query:
            path += "?" + url.query
        request = (f"{config.method} {path} HTTP/1.1\r\nHost: {url.netloc}\r\n"
                   "User-Agent: safe-fetch-guard/0.1.0\r\nAccept: */*\r\n"
                   "Accept-Encoding: gzip, deflate\r\nConnection: close\r\n\r\n")
        pending = memoryview(request.encode("ascii"))
        try:
            while pending:
                sent = _attempt(sock, lambda: sock.send(pending), selectors.EVENT_WRITE, remaining)
                pending = pending[sent:]
            response = _receive(_Stream(sock, remaining), config)
        except OSError:
            # The connection is usable by now: a reset or failed transfer is the
            # peer breaking the exchange, as the TypeScript transport reports it.
            remaining()
            raise SafeFetchError("RESPONSE_PROTOCOL") from None
        remaining()
        return response
