"""Parse numeric addresses without depending on platform resolver syntax."""

import re
from typing import Literal, NamedTuple


class Address(NamedTuple):
    bits: Literal[32, 128]
    value: int


def _ipv4(text: str) -> Address | None:
    parts = text.removesuffix(".").split(".")
    if len(parts) > 4:
        return None

    value = 0
    for index, part in enumerate(parts):
        if re.fullmatch(r"0[xX][0-9a-fA-F]*", part):
            number = int(part[2:] or "0", 16)
        elif re.fullmatch(r"0[0-7]*", part):
            number = int(part, 8)
        elif re.fullmatch(r"[1-9][0-9]*", part):
            number = int(part, 10)
        else:
            return None
        width = 8 * (4 - index) if index == len(parts) - 1 else 8
        if number >= 1 << width:
            return None
        value = (value << width) | number
    return Address(32, value)


def parse_address(text: str) -> Address | None:
    if not isinstance(text, str) or not 1 <= len(text) <= 253:
        return None
    if ":" not in text:
        return _ipv4(text)
    if "." in text:
        head, _, tail = text.rpartition(":")
        if not re.fullmatch(r"(?:0|[1-9][0-9]{0,2})(?:\.(?:0|[1-9][0-9]{0,2})){3}", tail):
            return None
        embedded = _ipv4(tail)
        if embedded is None:
            return None
        text = f"{head}:{embedded.value >> 16:x}:{embedded.value & 0xffff:x}"

    left_text, separator, right_text = text.partition("::")
    left = left_text.split(":") if left_text else []
    right = right_text.split(":") if right_text else []
    omitted = 8 - len(left) - len(right)
    if (separator and omitted < 1) or (not separator and omitted != 0):
        return None

    value = 0
    for word in left + ["0"] * omitted + right:
        if not re.fullmatch(r"[0-9a-fA-F]{1,4}", word):
            return None
        value = (value << 16) | int(word, 16)
    return Address(128, value)

class Prefix(NamedTuple):
    address: Address
    length: int


def _prefix(text: str) -> Prefix:
    host, _, length_text = text.partition("/")
    address = parse_address(host)
    if address is None or not re.fullmatch(r"0|[1-9][0-9]{0,2}", length_text):
        raise ValueError("Invalid prefix")
    length = int(length_text)
    if length > address.bits or address.value & ((1 << (address.bits - length)) - 1):
        raise ValueError("Invalid prefix")
    return Prefix(address, length)


def _contains(prefix: Prefix, address: Address) -> bool:
    shift = prefix.address.bits - prefix.length
    return prefix.address.bits == address.bits and (
        prefix.address.value >> shift == address.value >> shift
    )

# Range snapshot from packages/ts/src/ip.ts.
_BLOCKED = tuple(_prefix(text) for text in """
  0.0.0.0/8 10.0.0.0/8 100.64.0.0/10 127.0.0.0/8 169.254.0.0/16
  172.16.0.0/12 192.0.0.0/24 192.0.2.0/24 192.31.196.0/24 192.52.193.0/24
  192.88.99.0/24 192.168.0.0/16 192.175.48.0/24 198.18.0.0/15 198.51.100.0/24
  203.0.113.0/24 224.0.0.0/4 240.0.0.0/4 168.63.129.16/32
  2001::/23 2001:db8::/32 2002::/16 2620:4f:8000::/48 3fff::/20
""".split())

# Range snapshot from packages/ts/src/ip.ts.
_ALLOCATED = tuple(_prefix(text) for text in """
  2001:200::/23 2001:400::/23 2001:600::/23 2001:800::/22 2001:c00::/23
  2001:e00::/23 2001:1200::/23 2001:1400::/22 2001:1800::/23 2001:1a00::/23
  2001:1c00::/22 2001:2000::/19 2001:4000::/23 2001:4200::/23 2001:4400::/23
  2001:4600::/23 2001:4800::/23 2001:4a00::/23 2001:4c00::/23 2001:5000::/20
  2001:8000::/19 2001:a000::/20 2001:b000::/20 2003::/18 2400::/12
  2410::/12 2600::/12 2610::/23 2620::/23 2630::/12 2800::/12
  2a00::/12 2a10::/12 2c00::/12
""".split())


def is_public(address: Address) -> bool:
    return not any(_contains(prefix, address) for prefix in _BLOCKED) and (
        address.bits == 32 or any(_contains(prefix, address) for prefix in _ALLOCATED)
    )
