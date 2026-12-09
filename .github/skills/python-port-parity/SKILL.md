---
name: python-port-parity
description: "Port approved TypeScript semantics to Python or test requests/httpx adapter parity. Skip until Python work is authorized."
---

# Python parity

1. Read packages/py/AGENTS.md, the approved API contract, fixture contract and the TypeScript reference outcomes.
2. Map errors, supported options and URL normalization across runtimes. Document any unavoidable public difference in an ADR before changing the parity oracle.
3. Keep core installation dependency-free. Put requests and httpx integrations behind optional extras in pyproject.toml. Ensure adapter defaults cannot add a second DNS lookup, implicit proxy or automatic redirect.
4. Build wheel and sdist. Test a clean core-only environment and both adapter extras. Compare each shared fixture by ID, outcome and error code. Verify transport behavior with local doubles.

## Exit criteria

Packaging and parity evidence identifies tested versions, adapter modes, discrepancies and the owner of any unresolved difference.
