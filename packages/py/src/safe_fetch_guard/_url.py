"""Pure parsing and policy checks for HTTP destinations."""

import re
from dataclasses import dataclass
from typing import Any, NamedTuple
from urllib.parse import quote

from ._errors import SafeFetchError, redacted
from ._ip import (
    MAPPED, Address, Prefix, _contains, embedded_ipv4, format_address, is_public,
    parse_address, parse_prefix, translation_prefixes,
)


@dataclass(frozen=True)
class ValidatedUrl:
    href: str
    scheme: str
    hostname: str
    port: int
    host_kind: str


def _keys(value: object, allowed: tuple[str, ...]) -> dict[str, Any]:
    if type(value) is not dict or any(type(k) is not str or k not in allowed for k in value):
        raise SafeFetchError("INVALID_POLICY")
    return value


def _items(value: object, kind: type) -> tuple[Any, ...]:
    if type(value) not in (list, tuple) or not isinstance(value, (list, tuple)):
        raise SafeFetchError("INVALID_POLICY")
    if any(type(item) is not kind for item in value):
        raise SafeFetchError("INVALID_POLICY")
    return tuple(value)


def _dns(host: str) -> bool:
    return len(host) <= 253 and "." in host and all(
        re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
        for label in host.split(".")
    )


def _stable_label(label: str) -> bool:
    if not label.startswith("xn--"):
        return True
    try:
        decoded = label.encode("ascii").decode("idna")
        return bool(re.fullmatch(r"[a-z0-9\-\u00e0-\u00f6\u00f8-\u00ff]+", decoded)) and (
            decoded.encode("idna").decode("ascii") == label
        )
    except UnicodeError:
        return False


def _numeric_tail(host: str) -> bool:
    return bool(re.fullmatch(r"[0-9]+|0x[0-9a-f]*", host.rsplit(".", 1)[-1]))


@dataclass(frozen=True)
class Rules:
    hosts: frozenset[str | Address] | None
    cidrs: tuple[Prefix, ...] | None


def _rules(value: object) -> Rules:
    obj = _keys(value, ("hosts", "cidrs"))
    hosts: set[str | Address] = set()
    for host in _items(obj.get("hosts", ()), str):
        address = parse_address(host)
        if address is None and (not _dns(host) or _numeric_tail(host)):
            raise SafeFetchError("INVALID_POLICY")
        hosts.add(address or host)
    cidrs = tuple(parse_prefix(item) for item in _items(obj.get("cidrs", ()), str))
    return Rules(frozenset(hosts) if "hosts" in obj else None, cidrs if "cidrs" in obj else None)


@dataclass(frozen=True)
class Policy:
    schemes: tuple[str, ...]
    ports: dict[str, tuple[int, ...]]
    allow: Rules
    deny: Rules
    mixed_dns_answers: str
    nat64: tuple[Prefix, ...]


def compile_policy(value: object) -> Policy:
    obj = _keys(value, ("allowed_schemes", "allowed_ports", "allowlist", "denylist",
                        "mixed_dns_answers", "nat64_prefixes"))
    schemes = _items(obj.get("allowed_schemes", ("http", "https")), str)
    if any(s not in ("http", "https") for s in schemes):
        raise SafeFetchError("INVALID_POLICY")
    ports: dict[str, tuple[int, ...]] = {"http": (80,), "https": (443,)}
    for scheme, items in _keys(obj.get("allowed_ports", {}), ("http", "https")).items():
        numbers = _items(items, int)
        if any(not 1 <= n <= 65535 for n in numbers):
            raise SafeFetchError("INVALID_POLICY")
        ports[scheme] = numbers
    mixed = obj.get("mixed_dns_answers", "reject")
    if type(mixed) is not str or mixed not in ("reject", "filter"):
        raise SafeFetchError("INVALID_POLICY")
    try:
        return Policy(schemes, ports, _rules(obj.get("allowlist", {})), _rules(obj.get("denylist", {})),
                      mixed, translation_prefixes(_items(obj.get("nat64_prefixes", ()), str)))
    except ValueError:
        pass
    raise SafeFetchError("INVALID_POLICY")


def address_allowed(address: Address, policy: Policy) -> bool:
    translation = next((p for p in (MAPPED, *policy.nat64) if _contains(p, address)), None)
    effective = embedded_ipv4(address, translation) if translation else address
    if effective is None or not is_public(effective):
        return False
    def matches(p: Prefix) -> bool:
        return _contains(p, address) or _contains(p, effective)
    denied = policy.deny.hosts or frozenset()
    return (address not in denied and effective not in denied
            and not any(matches(p) for p in policy.deny.cidrs or ())
            and (policy.allow.cidrs is None or any(matches(p) for p in policy.allow.cidrs)))


def _path(raw: str) -> str:
    result: list[str] = []
    parts = raw.split("/")[1:]
    for index, part in enumerate(parts):
        dots = part.lower().replace("%2e", ".")
        if dots in (".", ".."):
            if dots == ".." and result:
                result.pop()
            if index == len(parts) - 1:
                result.append("")
        else:
            result.append(part)
    return quote("/" + "/".join(result), safe="/!$&'()*+,-.:;=@[]%_|~")


class _Reference(NamedTuple):
    scheme: str
    host: str
    bracketed: bool
    address: Address | None
    port: int | None
    remainder: str


def parse_reference(raw: str) -> _Reference:
    """Apply every syntax rule of an absolute URL, but no policy."""
    if type(raw) is not str or not raw or re.search(r"[\s\\\x00-\x1f\x7f\ufeff\ud800-\udfff]", raw):
        raise SafeFetchError("INVALID_URL")
    match = re.match(r"([a-zA-Z][a-zA-Z0-9+.\-]*)://", raw)
    if not match:
        raise SafeFetchError("INVALID_URL")
    scheme = match[1].lower()
    if scheme not in ("http", "https"):
        raise SafeFetchError("SCHEME")
    tail = raw[match.end():].partition("#")[0]
    authority = re.split(r"[/?]", tail, maxsplit=1)[0]
    if "@" in authority:
        raise SafeFetchError("CREDENTIALS")
    m = re.fullmatch(r"(\[[0-9A-Fa-f:.]+\]|[^:\[\]]+)(?::([0-9]+))?", authority)
    if not m or "%" in authority or not authority.isascii():
        raise SafeFetchError("HOST")
    host = m[1].lower()
    # A WHATWG URL parser fails on these before any name or policy check.
    port_text = (m[2] or "").lstrip("0") or "0"
    if not host.startswith("[") and host.endswith(".."):
        raise SafeFetchError("HOST")
    if len(port_text) > 5 or int(port_text) > 65535 or any(c in "<>^|" for c in host):
        raise SafeFetchError("INVALID_URL")
    bracketed = host.startswith("[")
    host = host[1:-1] if bracketed else host.removesuffix(".")
    if host.endswith("."):
        raise SafeFetchError("HOST")
    address = parse_address(host)
    if bracketed and (address is None or address.bits != 128):
        raise SafeFetchError("INVALID_URL")
    if address is None:
        if _numeric_tail(host):
            # Zero padding can push a valid address past the host length limit.
            squeezed = ".".join(re.sub(r"^(0x|0)0+(?=[0-9a-f])", r"\1", part)
                                for part in host.split("."))
            if len(host) > 253 and parse_address(squeezed) is not None:
                raise SafeFetchError("HOST")
            raise SafeFetchError("INVALID_URL")
        if not _dns(host) or host.endswith(".localhost") or any(
            not _stable_label(label) for label in host.split(".")
        ):
            raise SafeFetchError("HOST")
    else:
        host = format_address(address)
    return _Reference(scheme, host, bracketed, address,
                      int(port_text) if m[2] else None, tail[len(authority):])


def validate_compiled(raw: str, policy: Policy) -> ValidatedUrl:
    scheme, host, bracketed, address, explicit, remainder = parse_reference(raw)
    default = 443 if scheme == "https" else 80
    port = default if explicit is None else explicit
    if scheme not in policy.schemes:
        raise SafeFetchError("SCHEME")
    if port not in policy.ports[scheme]:
        raise SafeFetchError("PORT")
    key = address or host
    if key in (policy.deny.hosts or ()) or (
        policy.allow.hosts is not None and key not in policy.allow.hosts
    ):
        raise SafeFetchError("HOST")
    if address and not address_allowed(address, policy):
        raise SafeFetchError("ADDRESS")
    path, marker, query = remainder.partition("?")
    authority = f"[{host}]" if bracketed else host
    if port != default:
        authority += f":{port}"
    query = quote(query, safe="/?!$&()*+,-.:;=@[]%_|~^`{}")
    href = f"{scheme}://{authority}{_path(path)}{marker}{query}"
    return ValidatedUrl(href, scheme, host, port, "dns" if not address else f"ipv{4 if address.bits == 32 else 6}")


_DEFAULT_POLICY = object()


@redacted
def validate_url(input: str, policy: object = _DEFAULT_POLICY) -> ValidatedUrl:
    return validate_compiled(input, compile_policy({} if policy is _DEFAULT_POLICY else policy))
