# Conventions

Write repository content and code in English. Communicate project progress to the owner in Spanish. Label architectural proposals as drafts until an ADR records a decision.

- Use strict TypeScript. Treat external values as unknown until narrowed. Prefer explicit contracts for parser output, resolved addresses and transport inputs.
- Use camelCase for TS functions and options, PascalCase for types and exceptions, and snake_case for Python functions and options. Document semantic equivalents across languages.
- Keep policy decisions independent of I/O. Pass deadlines and cancellation explicitly. Translate dependency or OS exceptions at public boundaries into stable, redacted errors.
- Keep both core packages free of runtime dependencies. Python HTTP adapters may integrate with clients already installed by the caller. Keep development dependencies minimal, pin versions and commit lockfiles where applicable.
- Use Conventional Commits, for example `docs: clarify redirect budget`. Keep changes reviewable and link security-sensitive choices to numbered ADRs in docs/decisions/.
- Document supported runtime versions, units, return values, failure modes and security limitations at the public boundary. Mark future capabilities as planned until independently exercised.
