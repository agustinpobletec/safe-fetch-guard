"""Resolve each DNS hop once. Worker threads only return DNS observations."""

from collections.abc import Callable, Sequence
from ipaddress import IPv4Address, IPv6Address
from socket import AF_INET, AF_INET6, SOCK_STREAM, getaddrinfo
from threading import BoundedSemaphore, Event, Thread
from typing import cast

from ._errors import SafeFetchError
from ._ip import Address, format_address
from ._url import Policy, ValidatedUrl, address_allowed

Lookup = Callable[[str], Sequence[tuple[str, int]]]
Remaining = Callable[[], float]
_slots = BoundedSemaphore(16)


def native_lookup(name: str) -> list[tuple[str, int]]:
    answers = []
    for family, _, _, _, sockaddr in getaddrinfo(name, None, type=SOCK_STREAM):
        if family not in (AF_INET, AF_INET6):
            raise SafeFetchError("DNS")
        if family == AF_INET6 and cast(tuple[str, int, int, int], sockaddr)[3]:
            raise SafeFetchError("DNS")
        answers.append((str(sockaddr[0]), 4 if family == AF_INET else 6))
    return answers


def resolve_peers(target: ValidatedUrl, policy: Policy, lookup: Lookup, remaining: Remaining) -> list[str]:
    if target.host_kind != "dns":
        return [target.hostname]
    while not _slots.acquire(timeout=min(remaining(), 0.05)):
        pass
    done = Event()
    result: list[tuple[str, int]] = []

    def lookup_only() -> None:
        try:
            result.extend(lookup(target.hostname + "."))
        except Exception:
            result.clear()
        finally:
            _slots.release()
            done.set()

    try:
        remaining()
        Thread(target=lookup_only, daemon=True).start()
    except BaseException:
        _slots.release()
        raise
    while not done.wait(min(remaining(), 0.05)):
        pass
    remaining()
    if not result:
        raise SafeFetchError("DNS")
    peers: dict[str, None] = {}
    denied = False
    for answer in result:
        if not isinstance(answer, tuple) or len(answer) != 2:
            raise SafeFetchError("DNS")
        host, family = answer
        if type(host) is not str or "%" in host or family not in (4, 6):
            raise SafeFetchError("DNS")
        try:
            ip = IPv4Address(host) if family == 4 else IPv6Address(host)
        except ValueError:
            ip = None
        if ip is None:
            raise SafeFetchError("DNS")
        address = Address(32 if family == 4 else 128, int(ip))
        if address_allowed(address, policy):
            peers[format_address(address)] = None
        else:
            denied = True
    if not peers or (denied and policy.mixed_dns_answers == "reject"):
        raise SafeFetchError("ADDRESS")
    return list(peers)
