# TypeScript package

Read the root instructions, API_SPEC.md and ARCHITECTURE.md in docs/ai/ before editing. Use ts-library-dev for implementation and tester-owned shared fixtures for compatibility.

- Setup, lint, test and build commands are TBD in Phase 2. Once defined, use the committed package manager lockfile and record exact commands here.
- Use strict TypeScript, zero runtime dependencies, and explicit public types. Keep DNS and transport outside the pure validateUrl path.
- Exercise ESM imports, CJS require and type resolution against the same packed artifact. Check parity of exported functions and error codes.
- Keep production changes inside this package. A change to the shared API or policy requires an ADR and coordinated fixture review. Leave Python, CI and release credentials outside this scope.
