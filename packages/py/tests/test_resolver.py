import unittest
from socket import AF_INET, AF_INET6, AF_UNSPEC, SOCK_STREAM
from unittest.mock import MagicMock, patch

from safe_fetch_guard._errors import SafeFetchError
from safe_fetch_guard._resolver import native_lookup, resolve_peers
from safe_fetch_guard._url import ValidatedUrl, compile_policy


def target(host: str = "example.com", kind: str = "dns") -> ValidatedUrl:
    kind_name = "ipv4" if host.count(".") == 3 else kind
    return ValidatedUrl(f"https://{host}/", "https", host, 443, kind_name)


class ResolverTests(unittest.TestCase):
    def test_native_lookup(self) -> None:
        answers = [
            (AF_INET, SOCK_STREAM, 6, "", ("8.8.8.8", 0)),
            (AF_INET6, SOCK_STREAM, 6, "", ("2606:4700::1", 0, 0, 0)),
        ]
        with patch("safe_fetch_guard._resolver.getaddrinfo", return_value=answers):
            self.assertEqual(native_lookup("example.com"),
                             [("8.8.8.8", 4), ("2606:4700::1", 6)])

    def test_native_lookup_rejects_unsupported_answers(self) -> None:
        for answer in (
            [(AF_UNSPEC, SOCK_STREAM, 0, "", ("0.0.0.0", 0))],
            [(AF_INET6, SOCK_STREAM, 6, "", ("fe80::1", 0, 0, 1))],
        ):
            with self.subTest(answer=answer), \
                    patch("safe_fetch_guard._resolver.getaddrinfo", return_value=answer), \
                    self.assertRaises(SafeFetchError) as caught:
                native_lookup("example.com")
            self.assertEqual(caught.exception.code, "DNS")

    def test_literal_bypasses_lookup(self) -> None:
        names: list[str] = []

        def lookup(name: str) -> list[tuple[str, int]]:
            # Raising here would only be seen as a failed lookup, so record the call.
            names.append(name)
            return []

        peers = resolve_peers(target("8.8.8.8"), compile_policy({}), lookup, lambda: 1.0)
        self.assertEqual((peers, names), (["8.8.8.8"], []))

    def test_lookup_failure_and_filtering(self) -> None:
        def failed(name: str) -> list[tuple[str, int]]:
            raise OSError(name)

        with self.assertRaises(SafeFetchError) as caught:
            resolve_peers(target(), compile_policy({}), failed, lambda: 1.0)
        self.assertEqual(caught.exception.code, "DNS")
        answers = [("127.0.0.1", 4), ("8.8.8.8", 4)]
        policy = compile_policy({"mixed_dns_answers": "filter"})
        self.assertEqual(resolve_peers(target(), policy, lambda name: answers, lambda: 1.0),
                         ["8.8.8.8"])

    def test_slot_contention_and_expired_deadline(self) -> None:
        slots = MagicMock()
        slots.acquire.side_effect = [False, True]
        with patch("safe_fetch_guard._resolver._slots", slots):
            peers = resolve_peers(target(), compile_policy({}),
                                  lambda name: [("8.8.8.8", 4)], lambda: 1.0)
        self.assertEqual(peers, ["8.8.8.8"])
        self.assertEqual(slots.acquire.call_count, 2)
        slots.release.assert_called_once_with()

        calls: list[int] = []

        def expired() -> float:
            calls.append(1)
            if len(calls) == 1:
                return 1.0
            raise SafeFetchError("TIMEOUT")

        with self.assertRaises(SafeFetchError) as caught:
            resolve_peers(target(), compile_policy({}), lambda name: [], expired)
        self.assertEqual(caught.exception.code, "TIMEOUT")
        self.assertEqual(len(calls), 2)
