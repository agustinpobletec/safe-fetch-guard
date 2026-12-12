"""Public errors keep only their code: no raw cause, context or internal frames."""

import gc
import importlib
import importlib.abc
import pickle
import sys
import threading
import traceback
import unittest
import weakref
from unittest.mock import patch

from http_fixture import loopback
from safe_fetch_guard import SafeFetchError, safe_fetch, validate_url
from safe_fetch_guard._fetch import run_fetch
from safe_fetch_guard._resolver import Remaining
from safe_fetch_guard._transport import DialFailure, Response, request_peer
from safe_fetch_guard._url import ValidatedUrl
from safe_fetch_guard.adapters.httpx import safe_fetch_httpx
from safe_fetch_guard.adapters.requests import safe_fetch_requests

INTERNAL = ("_transport.py", "_resolver.py", "_url.py", "_options.py", "_ip.py")


def lookup(name: str) -> list[tuple[str, int]]:
    return [("8.8.8.8", 4)]


ADAPTERS = (("requests", safe_fetch_requests), ("httpx", safe_fetch_httpx))
# The input is in the URL and in an option, so keeping either one is visible.
SECRET_URL = "https://user:SECRET@example.com/"
SECRET_OPTIONS = {"policy": {"denylist": {"hosts": ["SECRET.example"]}}}


def package_frames(error: BaseException) -> list[tuple[str, str]]:
    """Name and locals of each package frame, following causes and contexts."""
    frames: list[tuple[str, str]] = []
    seen: set[int] = set()
    pending: list[BaseException | None] = [error]
    while pending:
        current = pending.pop()
        if current is None or id(current) in seen:
            continue
        seen.add(id(current))
        for frame, _ in traceback.walk_tb(current.__traceback__):
            if frame.f_globals.get("__name__", "").split(".")[0] == "safe_fetch_guard":
                frames.append((frame.f_code.co_name, repr(dict(frame.f_locals))))
        pending += [current.__cause__, current.__context__]
    return frames


class BrokenClient(importlib.abc.MetaPathFinder):
    """Make one client's import fail with a chained error that is not ImportError."""

    def __init__(self, name: str, failure: BaseException) -> None:
        self.name, self.failure = name, failure

    def find_spec(self, fullname: str, path: object, target: object = None) -> None:
        if fullname == self.name:
            try:
                raise KeyError("incomplete installation")
            except KeyError as cause:
                raise self.failure from cause


class Redaction(unittest.TestCase):
    def test_success_releases_caller_locals_without_cyclic_gc(self) -> None:
        class Marker:
            pass

        def caller() -> weakref.ReferenceType[Marker]:
            marker = Marker()
            validate_url("https://example.com/")
            return weakref.ref(marker)

        enabled = gc.isenabled()
        gc.disable()
        try:
            marker_ref = caller()
            self.assertIsNone(marker_ref())
        finally:
            if enabled:
                gc.enable()

    def assert_clean(self, error: SafeFetchError, code: str) -> None:
        self.assertEqual(error.code, code)
        self.assertIsNone(error.__cause__)
        self.assertIsNone(error.__context__)
        files = [frame.filename for frame in traceback.extract_tb(error.__traceback__)]
        self.assertEqual([name for name in files if name.endswith(INTERNAL)], [])
        self.assertNotIn("SECRET", "".join(traceback.format_exception_only(error)))
        held = [repr(value) for frame, _ in traceback.walk_tb(error.__traceback__)
                if "safe_fetch_guard" in frame.f_code.co_filename
                for value in frame.f_locals.values()]
        self.assertNotIn("SECRET", "".join(held))
        self.assertEqual(pickle.loads(pickle.dumps(error)).code, code)

    def check(self, code, call) -> None:  # type: ignore[no-untyped-def]
        # assertRaises would drop the traceback that this inspects.
        try:
            call()
        except SafeFetchError as error:
            self.assert_clean(error, code)
        else:
            self.fail("no error raised")

    def test_raw_causes_from_the_exchange_are_dropped(self) -> None:
        def raw(*args: object) -> Response:
            raise OSError("SECRET")

        def chained(*args: object) -> Response:
            try:
                raise ValueError("SECRET")
            except ValueError:
                raise SafeFetchError("TLS") from None

        def refused(*args: object) -> Response:
            raise DialFailure()

        for request, code in ((raw, "CONNECTION"), (chained, "TLS"), (refused, "CONNECTION")):
            with self.subTest(request=request.__name__):
                self.check(code, lambda: run_fetch("https://example.com/", {}, lookup, request))

    def test_base_exceptions_keep_their_type_without_package_url_frames(self) -> None:
        url = "https://example.com/private?SECRET"
        failure = KeyboardInterrupt("caller interrupted")
        original_cause = RuntimeError("internal cause")

        def interrupt(*args: object) -> Response:
            try:
                raise original_cause
            except RuntimeError as cause:
                raise failure from cause

        with patch("safe_fetch_guard._fetch.native_lookup", lookup), \
                patch("safe_fetch_guard._transport.request_peer", side_effect=interrupt):
            try:
                safe_fetch(url)
            except KeyboardInterrupt as error:
                self.assertIs(error, failure)
                self.assertIs(error.__cause__, original_cause)
                self.assertIs(error.__context__, original_cause)
                frames = package_frames(error)
                self.assertIn("safe_fetch", [name for name, _ in frames])
                self.assertIn("run_fetch", [name for name, _ in frames])
                self.assertIn("_follow", [name for name, _ in frames])
                self.assertEqual([name for name, held in frames if "SECRET" in held], [])
                self.assertNotIn("SECRET", "".join(traceback.format_exception(error)))
            else:
                self.fail("the interrupt was not propagated")

    def test_cancellation_while_handling_a_raw_error(self) -> None:
        signal = threading.Event()

        def request(*args: object) -> Response:
            signal.set()
            raise OSError("SECRET")

        self.check("ABORTED", lambda: run_fetch(
            "https://example.com/", {"signal": signal}, lookup, request))

    def test_server_bytes_are_not_reachable(self) -> None:
        for wire, code in (
            (b"SECRET\r\n\r\n", "RESPONSE_PROTOCOL"),
            (b"HTTP/1.1 200 OK\r\nContent-Encoding: gzip\r\nContent-Length: 6\r\n\r\nSECRET",
             "RESPONSE_ENCODING"),
        ):
            with self.subTest(code=code), loopback([wire], strict=True) as port:
                def request(target: ValidatedUrl, peer: str, config: object,
                            remaining: Remaining, port: int = port) -> Response | str:
                    local = ValidatedUrl(f"http://fixture.example:{port}/", "http",
                                         "fixture.example", port, "dns")
                    return request_peer(local, "127.0.0.1", config, remaining)  # type: ignore[arg-type]

                self.check(code, lambda: run_fetch("https://example.com/", {}, lookup, request))

    def test_public_entry_points(self) -> None:
        long = "https://8.8.8.8/" + "SECRET" * 20000
        self.check("HOST", lambda: validate_url("http://[zz]SECRET/"))
        self.check("INVALID_POLICY", lambda: validate_url("https://8.8.8.8/", {"SECRET": 1}))
        self.check("INVALID_POLICY", lambda: safe_fetch("https://8.8.8.8/", SECRET=1))
        self.check("CREDENTIALS", lambda: safe_fetch("https://user:SECRET@example.com/"))
        self.check("CREDENTIALS", lambda: validate_url("https://user:SECRET@example.com/"))
        self.check("ADDRESS", lambda: safe_fetch_httpx("http://127.0.0.1/SECRET"))
        self.check("ADDRESS", lambda: safe_fetch_requests("http://127.0.0.1/SECRET"))
        self.check("ADDRESS", lambda: safe_fetch_httpx(long.replace("8.8.8.8", "127.0.0.1")))

    def assert_frames_hold_no_input(self, error: BaseException, entry: str) -> None:
        frames = package_frames(error)
        # Guards against passing because no package frame was inspected.
        self.assertIn(entry, [name for name, _ in frames])
        self.assertEqual([name for name, held in frames if "SECRET" in held], [])

    # These use try/except because assertRaises clears the frames being inspected.
    def test_a_missing_client_library_leaves_no_input_in_frames(self) -> None:
        for name, adapter in ADAPTERS:
            with self.subTest(client=name), patch.dict(sys.modules, {name: None}):
                with self.assertRaises(ModuleNotFoundError) as expected:
                    importlib.import_module(name)
                try:
                    adapter(SECRET_URL, **SECRET_OPTIONS)
                except ModuleNotFoundError as error:
                    self.assertIs(type(error), ModuleNotFoundError)
                    self.assertEqual(error.name, name)
                    self.assertEqual(error.args, expected.exception.args)
                    self.assertEqual(error.path, expected.exception.path)
                    self.assertIsNone(error.__cause__)
                    self.assertIsNone(error.__context__)
                    self.assertNotIn("SECRET", repr(vars(error)))
                    formatted = "".join(traceback.format_exception(error))
                    self.assertNotIn(SECRET_URL, formatted)
                    self.assertNotIn("SECRET.example", formatted)
                    self.assert_frames_hold_no_input(error, adapter.__name__)
                else:
                    self.fail("no error raised")

    def test_a_client_failing_to_import_leaves_no_input_in_frames(self) -> None:
        class Interrupt(BaseException):
            pass

        for name, adapter in ADAPTERS:
            for failure in (RuntimeError("broken client"), Interrupt()):
                finder = BrokenClient(name, failure)
                with (self.subTest(client=name, failure=type(failure).__name__),
                      patch.dict(sys.modules), patch.object(sys, "meta_path", [finder, *sys.meta_path])):
                    sys.modules.pop(name, None)
                    try:
                        adapter(SECRET_URL, **SECRET_OPTIONS)
                    except type(failure) as error:
                        self.assertIs(error, failure)
                        self.assertIsInstance(error.__cause__, KeyError)
                        self.assert_frames_hold_no_input(error, adapter.__name__)
                    else:
                        self.fail("no error raised")

    def test_misuse_errors_hold_no_input_either(self) -> None:
        for entry, parameter in (
            (safe_fetch, "input"), (safe_fetch_requests, "url"), (safe_fetch_httpx, "url"),
        ):
            # Extra positional, repeated first argument and missing first argument.
            for args, kwargs in (
                ((SECRET_URL, "extra"), SECRET_OPTIONS),
                ((SECRET_URL,), {parameter: SECRET_URL}),
                ((), SECRET_OPTIONS),
            ):
                with self.subTest(entry=entry.__name__, args=len(args), kwargs=list(kwargs)):
                    try:
                        entry(*args, **kwargs)  # type: ignore[operator]
                    except TypeError as error:
                        self.assert_frames_hold_no_input(error, "wrapper")
                    else:
                        self.fail("no error raised")


if __name__ == "__main__":
    unittest.main()
