# Project state

Last updated: 2026-12-08

## Current phase

Phase 1 research and design delivered for owner review. Phase 2 requires explicit approval.

## Completed tasks

- Documented the proposed scope, trust boundaries, API, conventions, test strategy, release controls and phase gates as planning context.
- Recorded the requested working language, defensive purpose, zero-runtime-dependency policy and truthful adoption measures.
- Integrated eleven repository skills, seven agent roles, scoped instructions, contributor templates and three offline-capable utilities.
- 2026-12-08, bootstrap coordinator: ran `python scripts/bootstrap`, `python scripts/check-context` and `python scripts/check-all` successfully. Context validation covered 36 files. Package lint, test and build were explicitly skipped. Live discovery in a fresh trusted Codex session remains unverified.

## Phase 1 handoff (2026-12-08)

- Reviewed npm and PyPI package contracts and release signals. Recorded evidence and uncertainties in docs/research/2026-12-08-ssrf-packages.md.
- Proposed the API, trust boundary, defaults, runtime matrix and verification criteria in DESIGN.md and ADR 0001. Synchronized the architecture, API, threat model, testing strategy, brief and roadmap.
- Next owner: maintainer. Review raw string inputs, GET/HEAD scope, blanket denials of mapped/NAT64 ranges and Python 3.10 legacy compatibility. Runtime conformance and adapter support require later implementation evidence.
- Hosted repository ownership and publishing identities remain future decisions. Wait for explicit approval before implementing Phase 2.
- Verification: check-all passed context validation (36 files), package commands skipped as scheduled. Local Markdown target files resolved and Git whitespace checks passed.
