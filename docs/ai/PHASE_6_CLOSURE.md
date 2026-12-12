# Phase 6 closure evidence

Exit criterion ([ROADMAP.md](ROADMAP.md)): shared fixtures, package installation and adapter transport checks pass.

## Where each result comes from

| Source | Tree | What it covers |
| --- | --- | --- |
| [CI run #27](https://github.com/agustinpobletec/safe-fetch-guard/actions/runs/48470305639), reported by the owner and not read by an agent session | `25a80eb` | 11 of 11 jobs passed. Node 22: 191 of 191 tests, parity, package check and docs. Ubuntu: the TCP reset test. Python 3.12 on Ubuntu: 119 tests, wheel and sdist verification, 99.41% lines and 98.43% branches. Python 3.15 on Ubuntu and Windows: mypy, 119 tests and parity. Python 3.10 passed and stays non-blocking |
| [Hosted closure run](https://github.com/agustinpobletec/safe-fetch-guard/actions/runs/48492943250) | `4327070` | All 11 jobs passed with the closure tests. Python 3.12 on Ubuntu ran 133 tests and verified the wheel and sdist. Coverage was 99.41% of lines and 98.43% of branches |
| Local run, Windows, CPython 3.12.10 | `ae3310d` | 133 Python tests passed with the additional CI-06 assertions |

No release workflow (`release.yml`, `release-python.yml`) was exercised by CI run #27 or locally. CodeQL, Dependency Review and Scorecard did not run for this branch.

The abbreviated commit IDs in the historical records below identify the pre-anonymization history and may not resolve on the rewritten public refs. Current post-rewrite status is recorded in the Phase 7 checkpoint and the CI-06 follow-up at the end of this file.

## Adapters

Both adapters parse the options, call the core `safe_fetch` with them and build the client's response object from the result ([requests](../../packages/py/src/safe_fetch_guard/adapters/requests.py), [httpx](../../packages/py/src/safe_fetch_guard/adapters/httpx.py)). They never dial.

Until this audit every adapter test that got past address checks replaced `safe_fetch` with a double, so nothing showed that an adapter reached the transport or passed its options on. [test_closure.py](../../packages/py/tests/test_closure.py) now runs `safe_fetch`, `safe_fetch_requests` and `safe_fetch_httpx` through the real core and transport. Only name resolution and the destination of the socket connection are replaced.

| Guarantee | Test in `test_closure.py` | What it asserts, for all three entry points |
| --- | --- | --- |
| Pinned IP | `test_the_validated_address_is_the_one_dialed` | One lookup, the approved numeric address is dialed, no resolution inside the transport, `Host` is the URL authority |
| SNI and TLS verification | `test_identity_and_trust_hold_through_every_entry_point` | SNI is the host name; wrong name, untrusted issuer and an IP address missing from the certificate give `TLS` |
| Revalidation on every hop | `test_every_redirect_hop_is_revalidated`, `test_each_hop_is_resolved_and_pinned_again` | Private literals, a name resolving to loopback, another scheme and a denylisted host are refused at the second and third hop without dialing them; each hop is resolved and pinned |
| Caller headers and transport knobs | `test_non_empty_headers_are_rejected_before_any_lookup` | `INVALID_POLICY` with no lookup or dial for `headers`, `verify` and `proxies` |
| Limits and options | `test_caller_options_reach_the_transport` | Denylist, signal, byte limit, method, redirect limit and deadline take effect |
| Proxy variables | `test_proxy_variables_are_ignored` | The approved address is dialed and the request line is in origin form |

The core's dedicated tests cover header size, framing, decoding and concatenated gzip members. Adapter tests cover the caller's decoded-body limit and deadline. The remaining detailed bounds are supported by the shared transport and its core tests.

Not carried over by delegation, and tested only as far as `test_requests_adapter.py` and `test_httpx_adapter.py` go: the client response object. `elapsed`, `history` and `raw` carry no real data, `requests` leaves `cookies` empty, `httpx` replaces the server reason and adds `Content-Length`, and `safe_fetch_httpx` rejects URLs over 65,536 characters.

The extras are installed and exercised only at `requests` 2.34.2 and `httpx` 0.29.0, from the source tree. The declared lower bounds (`requests>=2.31`, `httpx>=0.27`) are untested, and `verify-python-pack` only locates the adapter modules in the built wheel and sdist.

Mutation check: 14 injected faults (adapters or `safe_fetch` dropping options or bypassing the core, hops using the default policy, unfiltered later DNS answers, re-resolution, disabled TLS checks, accepted headers, kept hop-by-hop fields, honoured proxy variables, late dial, accepted `Transfer-Encoding` with `Content-Length` or status 101) each made at least one of these tests fail. An independent review then found four faults that passed the whole suite (a rule lapsing after the first redirect, unfiltered answers from the third hop, an honoured `HTTPS_PROXY`, an exposed `Transfer-Encoding`) and that these tests could connect off loopback under a regression. All were fixed; those four, a wrong HTTPS dial and a dial around the replaced seam now fail the tests.

## TypeScript package archive

`npm run verify:pack` builds the archive, installs it offline in an empty project, loads it with `import` and `require`, checks that the exports are exactly `SafeFetchError`, `safeFetch` and `validateUrl`, and type-checks an `.mts` and a `.cts` consumer with `NodeNext` and `--strict`, including that a `headers` option is a type error ([verify-pack.mjs](../../packages/ts/scripts/verify-pack.mjs)). It passed in every Node job of CI run #27 and locally.

Local archive `agustinpobletec-safe-fetch-guard-0.1.0.tgz` (code identical to `25a80eb`, npm 11.21.3): 58 entries, 32,423 bytes packed, SHA-256 `b5f8d2851f44a374a04fde7161b46520e96fa2e5890f3fd74d4911886532b2d6`. No archive from hosted CI is retained.

The compiler is TypeScript 7.0.2 ([ADR 0010](../decisions/0010-typescript-7-toolchain.md)). That ADR's comparison with the 5.9.3 output was local and is not repeated by CI.

## Divergences in force

| Record | Divergence |
| --- | --- |
| [ADR 0009](../decisions/0009-python-core-and-parity.md) | Python has no Brotli: it omits `br` and answers `RESPONSE_ENCODING`, also for bodyless responses |
| [ADR 0011](../decisions/0011-parity-tightening-after-review.md) | Python rejects, and TypeScript accepts, surplus bytes already received, a bare line feed before the status line and an empty chunk extension name. The 16 KiB head limit is counted differently. Two cases give timing-dependent codes |
| [ADR 0012](../decisions/0012-python-rejects-unverified-idn-labels.md) | Python rejects `xn--` labels that TypeScript accepts. On Node 22 some give `INVALID_URL` in TypeScript and `HOST` in Python |
| [Python README](../../packages/py/README.md), no ADR yet | Python rejects a `Content-Encoding` padded with a non-breaking space; TLS trust inputs differ (`SSL_CERT_FILE` against `NODE_EXTRA_CA_CERTS`); `None` is not an omitted option |

Shared fixtures compare decisions and error codes with the default policy and an injected transport. Wire behaviour is checked separately against controlled peers. Different trust configuration can cause either runtime to reject a certificate the other accepts.

## Post-closure follow-ups (2026-12-10)

These commits came after the closure. They are local to `phase-6-integrate`: `main` and `origin/phase-6-integrate` are at `4327070`, and no hosted run covers them. The evidence above does not include them. Their local verification is recorded in [STATE.md](STATE.md#phase-6-closure-and-phase-7-entry-2026-12-10).

| Commit | Change | Register |
| --- | --- | --- |
| `230848f` | `check-docs` requires every release version literal to match, including the Python `User-Agent` | — |
| `2258895` | Python tests fail when a scripted peer or stage is never exercised, in the places listed below | CI-06, accepted for 0.1.0 |
| `acc092e` | A missing or failing adapter client no longer leaves the URL or options in the package's traceback frames. An exception outside `Exception` raised during a fetch still can | CL-09 fixed; PC-02 open |
| `1751947` | The npm publish step of `release.yml` passes the tarball as a local file. The workflow has never run and `main` still has the old step | PC-01 |
| `30c8f4b` | Strict fixtures require a complete request head; the `Transfer-Encoding` with `Content-Length` case uses a valid chunked body | CI-06 |
| `9841fd6` | `check-docs` pins the three publish lines and rejects any other `npm publish` in a workflow | PC-01 |
| `b13d289` | The Python release workflow dates archive members from the commit. Local builds were byte-identical this way; the workflow has never run | — |

### CL-09 local verification

On 2026-12-11, both missing-client subtests passed on Windows with CPython 3.12.10. They check that the adapters preserve the native `ModuleNotFoundError` and that the exception, formatted traceback and package frame locals omit the input. A separate `python -S` check confirmed the same behavior with both clients absent from the import path.

Both subtests failed on the retained package frame locals when the adapter files from `acc092e^` were restored in a temporary copy. The full Python suite passed 135 tests with 99.42% line coverage and 98.43% branch coverage. Ruff, strict mypy, parity for 42 fixtures, 7 options and 17 errors, and offline wheel and sdist verification passed locally.

A second 135-test run also passed and logged a connection reset in a background thread in the existing `test_local_tls.py` fixture.

## Weak tests that remain (CI-06, accepted for 0.1.0)

| Weakness | What can pass unnoticed | State | Affects the criterion |
| --- | --- | --- | --- |
| The server-bytes `RESPONSE_PROTOCOL` subcase of the redaction test (`test_redaction.py`) | A server that failed before answering looked like the rejected bytes | Fixed in `2258895`: strict fixture mode | No |
| Hand-written TLS servers (`test_closure.py`, `test_local_tls.py`) swallow server errors | A server-side failure can hide behind an expected client error. The TLS fixtures now record server errors and allow only the expected TLS alert or peer disconnect for rejection cases | Fixed locally in `fd485f9`; `test_local_tls.py` now also asserts in `finally` when the client raises | No |
| Wire rejection tests assert only `RESPONSE_PROTOCOL` | A rejection for another reason, including one raised before the response is read. Without strict mode, also a server that failed before answering | Fixed locally in `fd485f9`: assert the exact refused response head was read by the client | No |
| Strict fixture mode did not require a complete request head (`http_fixture.py`) | A request cut short by the client was still answered | Fixed in `30c8f4b` | No |
| The connect and send cancellation tests double the blocking call (`test_cancellation.py`) | Behaviour of a really blocked socket call | Open; the tests enter the simulated pending stage and verify cancellation | No |
| `loopback_only` raises `AssertionError` inside `run_fetch` (`test_closure.py`) | The off-loopback dial is refused, but the assertion can be translated into a public error | Fixed locally in `fd485f9`: record the attempt and assert after the fetch boundary | No |
| The adapter tests double the client's `send` with an `AssertionError` | An unexpected call can be translated into a public error | Fixed locally in `fd485f9`: also assert that `send` was not called | No |
| The trailing numeric dots case in `test_url.py` asserts no error code | Any `SafeFetchError` passes | Fixed locally in `fd485f9`: require `HOST` | No |

None affects the Phase 6 criterion.

The local follow-up `ae3310d` checks that a DNS worker actually fails at `Thread.start`, that the resolver releases its slot, and that no dial occurs. It also records DNS and dial calls for a pre-aborted request.

`test_send` was part of CI-06 and affected an acceptance line of [DESIGN.md](../../DESIGN.md) (cancellation and deadline in each stage). It now asserts that the send was reached, and each stage also runs with the deadline.

## CI-06 follow-up (2026-12-12)

Commit `fd485f9` closes the consumed wire-head, off-loopback assertion, adapter `send` and trailing numeric-dot rows. Its TLS server-error checks were initially placed after a `finally`, which meant an expected client TLS error bypassed them. The local follow-up moves those assertions into `finally` after the worker joins; all 137 Python tests pass. Only the OS-blocked connect/send coverage remains open: an isolated loopback test has no deterministic way to leave the kernel call pending, so those two cases still inject `BlockingIOError` and selector readiness. This test-only limitation does not affect a Phase 6 or Phase 7 acceptance criterion; the owner explicitly accepted it for 0.1.0 on 2026-12-12.

The post-CI #59 review also found PC-03: `redacted()` captured its frame on every call, which could form a cycle through `f_back` and retain caller locals until cyclic GC. Commit `b6137aa` captures the frame only while handling `BaseException`; a weak-reference regression test passes with cyclic GC disabled. The wheel and sdist were rebuilt and installed offline in fresh environments; hosted CI is pending.

## Open before other milestones

The owner steps are in [PHASE_7_OWNER_CHECKLIST.md](PHASE_7_OWNER_CHECKLIST.md).

- **Before the repository is public:** the owner authorized anonymizing the pushed history and retaining the original privately. The targeted scan of 20 fetched refs found no match for the personal email, local path or credential patterns. Repeat the targeted scan after the final release candidate push and include its Actions logs before changing visibility; those scans do not prove that every possible secret is absent.
- **Local package checks:** wheel installs exercised each adapter at its declared minimum version as recorded in [PHASE_7_ARTIFACTS.md](PHASE_7_ARTIFACTS.md#installation-checks). `check-docs` checks the Python `User-Agent` literal against the package version. Deriving the value from package metadata remains a follow-up.
- **Before a release:** integrate the final CI-verified 0.1.0 candidate into `main` after owner approval, then run the release verification on that reviewed commit.
- **Product, low (historical):** PC-02 was fixed in `fd485f9`. PC-03 was found in post-CI #59 review and fixed in `b6137aa`; the rebuilt Python artifacts passed clean offline installs, and CI #62 passed all 11 jobs on evidence descendant `f9b1b3f`.
