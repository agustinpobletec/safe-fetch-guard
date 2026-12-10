"""One direct HTTP/1.1 exchange with a previously approved numeric peer."""

import errno
import http.client
import io
import socket
import ssl
import zlib
from collections.abc import Callable, Iterator
from contextlib import ExitStack
from dataclasses import dataclass
from typing import Any, cast
from urllib.parse import urlsplit

from ._errors import SafeFetchError
from ._options import RequestConfiguration
from ._url import ValidatedUrl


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
                        raise SafeFetchError("RESPONSE_ENCODING")
                    decoder = zlib.decompressobj(31)
                output.extend(decoder.decompress(chunk, limit - len(output) + 1))
                if len(output) > limit:
                    raise SafeFetchError("RESPONSE_LIMIT")
                chunk = decoder.unused_data if decoder.eof else decoder.unconsumed_tail
        if coding != "identity" and not decoder.eof:
            raise SafeFetchError("RESPONSE_ENCODING")
    except zlib.error:
        pass
    else:
        return bytes(output)
    raise SafeFetchError("RESPONSE_ENCODING")


class _Reader(io.RawIOBase):
    def __init__(self, sock: socket.socket, remaining: Callable[[], float]) -> None:
        self.sock = sock
        self.remaining = remaining

    def readable(self) -> bool:
        return True

    def readinto(self, buffer: Any) -> int:
        self.sock.settimeout(self.remaining())
        return self.sock.recv_into(buffer)


class _Buffer(io.BufferedReader):
    header_budget: int | None = 16384

    def readline(self, size: int | None = -1) -> bytes:
        if self.header_budget is None:
            return super().readline(size)
        maximum = self.header_budget + 1
        requested = -1 if size is None else size
        line = super().readline(min(requested, maximum) if requested >= 0 else maximum)
        self.header_budget -= len(line)
        if self.header_budget < 0:
            raise SafeFetchError("RESPONSE_PROTOCOL")
        return line


class _Input:
    def __init__(self, reader: _Buffer) -> None:
        self.reader = reader

    def makefile(self, mode: str) -> _Buffer:
        return self.reader


def request_peer(target: ValidatedUrl, peer: str, config: RequestConfiguration,
                 remaining: Callable[[], float]) -> Response | str:
    family = socket.AF_INET6 if ":" in peer else socket.AF_INET
    socket.inet_pton(family, peer)
    with ExitStack() as stack:
        sock = stack.enter_context(socket.socket(family, socket.SOCK_STREAM))
        sock.settimeout(remaining())
        try:
            sock.connect((peer, target.port))
        except OSError as error:
            remaining()
            if error.errno in (errno.ECONNREFUSED, errno.ECONNRESET, errno.EHOSTUNREACH,
                               errno.ENETUNREACH, errno.EADDRNOTAVAIL, errno.ETIMEDOUT):
                raise DialFailure() from None
            raise SafeFetchError("CONNECTION") from None
        if target.scheme == "https":
            context = ssl.create_default_context()
            sock.settimeout(remaining())
            try:
                sock = stack.enter_context(context.wrap_socket(sock, server_hostname=target.hostname))
            except (ssl.SSLError, OSError):
                remaining()
                raise SafeFetchError("TLS") from None
        url = urlsplit(target.href)
        path = url.path or "/"
        if "?" in target.href:
            path += "?" + url.query
        request = (f"{config.method} {path} HTTP/1.1\r\nHost: {url.netloc}\r\n"
                   "User-Agent: safe-fetch-guard/0.1.0\r\nAccept: */*\r\n"
                   "Accept-Encoding: gzip, deflate\r\nConnection: close\r\n\r\n")
        sock.settimeout(remaining())
        sock.sendall(request.encode("ascii"))
        reader = stack.enter_context(_Buffer(_Reader(sock, remaining)))
        response = stack.enter_context(
            http.client.HTTPResponse(cast("socket.socket", _Input(reader)), method=config.method)
        )
        try:
            response.begin()
            if response.headers.defects:
                raise SafeFetchError("RESPONSE_PROTOCOL")
            lengths = response.headers.get_all("Content-Length", [])
            transfer = response.headers.get_all("Transfer-Encoding", [])
            if (len(lengths) > 1 or lengths and (not lengths[0].isascii() or not lengths[0].isdecimal())
                    or transfer and (lengths or [v.lower() for v in transfer] != ["chunked"])):
                raise SafeFetchError("RESPONSE_PROTOCOL")
            reader.header_budget = None
            if response.status in (301, 302, 303, 307, 308):
                locations = response.headers.get_all("Location", [])
                if len(locations) != 1 or not locations[0]:
                    raise SafeFetchError("REDIRECT")
                return locations[0]
            codings = response.headers.get_all("Content-Encoding", ["identity"])
            coding = codings[0].strip().lower()
            if len(codings) != 1 or coding not in ("gzip", "deflate", "identity"):
                raise SafeFetchError("RESPONSE_ENCODING")
            excluded = set("connection keep-alive proxy-authenticate proxy-authorization te trailer transfer-encoding upgrade content-length".split())
            for field in response.headers.get_all("Connection", []):
                excluded.update(token.strip().lower() for token in field.split(","))
            if coding != "identity":
                excluded.add("content-encoding")
            headers = tuple((k.lower(), v) for k, v in response.getheaders() if k.lower() not in excluded)
            body = None
            if config.method != "HEAD" and response.status not in (204, 205, 304):
                body = decode(iter(lambda: response.read1(16384), b""), coding, config.max_response_bytes)
                if response.length:
                    raise SafeFetchError("RESPONSE_PROTOCOL")
            remaining()
            return Response(response.status, response.reason, headers, body)
        except http.client.HTTPException:
            raise SafeFetchError("RESPONSE_PROTOCOL") from None
