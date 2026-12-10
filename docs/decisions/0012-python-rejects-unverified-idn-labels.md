# 0012: Python rejects internationalized labels it cannot verify

- Status: Accepted
- Date: 2026-12-09

## Context

The TypeScript reference delegates `xn--` labels to the WHATWG URL parser, which applies IDNA mapping and validation. The Python standard library only implements IDNA 2003 and cannot reproduce those decisions. The Python port accepts an `xn--` label only when it decodes to Latin-1 letters, digits and hyphens and re-encodes to the same text, and otherwise raises `HOST`. So `https://example.xn--p1ai/` and other non-Latin names that TypeScript accepts are rejected.

## Decision

Keep the conservative rejection for 0.x. The owner decided this on 2026-12-09. The Python port will not add a runtime dependency or an incomplete IDNA implementation before the first release.

`scripts/check-parity` asserts both sides of the difference, and `packages/py/tests/test_punycode.py` covers the accepted, rejected and malformed forms, so a change in either language fails a check.

## Consequences

Python callers cannot fetch names in most non-Latin scripts. The failure is closed: no request is made. Compatibility is tracked in `ROADMAP.md`; changing the behaviour needs a new ADR with IDNA 2008 test vectors and no runtime dependency.

## Update (2026-12-10): the reference outcome depends on the Node line

The URL parser in Node 22 (`ada` 2.x) validates ASCII `xn--` labels, so the reference rejects `https://xn--a.example/` and `https://xn--.example/` with `INVALID_URL`. Node 24 and 26 (`ada` 4) accept the first and reject the second with `HOST`. Python keeps `HOST` for both. Neither line connects to anything Python refuses. `scripts/check-parity` asserts the expected code per `ada` major. The Node 22 outcomes come from reading its source; the owner reports that parity passed on Node 22 in CI run #27 on `25a80eb`.
