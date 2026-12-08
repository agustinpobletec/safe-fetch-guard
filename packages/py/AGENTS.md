# Python port

Use python-port-parity in Phase 6. Read docs/ai/API_SPEC.md and TESTING_STRATEGY.md. Treat the shared corpus and approved policy decisions as the cross-language contract.

- Setup, lint, test and build commands are TBD until packaging is defined. Verify both wheel and sdist in clean environments.
- Keep the core importable using only the standard library. Provide requests and httpx integration through optional, explicitly selected adapters. Test each supported adapter and the core-only installation.
- Preserve stable error categories and redaction. Compare decisions with the TypeScript runner by fixture ID.
- Keep edits in packages/py. Propose a shared policy change through an ADR before modifying fixtures or the TypeScript reference.
