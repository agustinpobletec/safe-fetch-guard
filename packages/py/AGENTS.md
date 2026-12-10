# Python port

Use python-port-parity in Phase 6. Read docs/ai/API_SPEC.md and TESTING_STRATEGY.md. Treat the shared corpus and approved policy decisions as the cross-language contract. ADR 0009 records the core and adapter decisions.

- Core is standard-library only. Optional `requests` and `httpx` adapters live in `safe_fetch_guard/adapters/` and reuse the guarded core transport; they must not add a second DNS lookup, proxy, cookie jar, redirect chain or retry behavior.
- From `packages/py` with pinned dev tools installed: `python -m ruff check src tests`, `python -m mypy`, `python -m unittest discover -s tests` (with `PYTHONPATH=src`, or the package installed, also for coverage), coverage via `python -m coverage run --branch -m unittest discover -s tests` and `scripts/check-python-coverage <coverage.json>`.
- From the repository root: `python scripts/check-parity` after building TypeScript, and `python scripts/verify-python-pack` for wheel/sdist installation checks.
- Preserve stable error categories and redaction. Compare decisions with the TypeScript runner by fixture ID. Wire-level differences are recorded in ADRs 0009 and 0011 and in the README; add new ones there.
- Keep edits in packages/py. Propose a shared policy change through an ADR before modifying fixtures or the TypeScript reference.
