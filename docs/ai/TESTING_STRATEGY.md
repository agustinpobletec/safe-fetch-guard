# Testing strategy

This is a verification plan. The environment bootstrap supplies no library tests or coverage result.

1. Use fast unit tests for parser, numeric normalization, prefix boundaries, URL policy precedence and redacted error codes. Cover just inside and outside each supported range.
2. Use property tests for normalization idempotence, equivalent address representations and monotonic restriction when a deny rule is added. Store failing seeds and minimize regressions.
3. Drive both language suites from the same language-neutral JSON cases in fixtures/evasion/. Each case needs a stable ID, category, input, expected decision or error code and a verifiable public reference. Keep DNS and transport deterministic.
4. Use a fake DNS resolver with changing snapshots and a recording connector. Assert resolution count, accepted peer, original authority, TLS name, cleanup and zero connections on denial. Test redirect chains, mixed answers, timeout and response bounds without contacting metadata endpoints or external targets.
5. Exercise the normal public API with controlled local transport fixtures and inspect ESM/CJS imports, declarations, Python wheels and optional adapters. Compare outcomes by fixture ID and document any approved runtime-specific exception.

Require at least 95% coverage for production code in each language. Apply the per-language metrics in [DESIGN.md](../../DESIGN.md#acceptance-criteria) to production sources. Exclude generated declarations, build artifacts and test harnesses. A covered line alone does not establish that a network invariant holds. Gate parity on decisions and error categories, and investigate every unexplained divergence.
