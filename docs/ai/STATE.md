# Project state

Last updated: 2026-12-08

## Current phase

Phase 2 authorized. Implementation in progress under accepted ADR 0003.

## Completed tasks

- Documented the proposed scope, trust boundaries, API, conventions, test strategy, release controls and phase gates as planning context.
- Recorded the requested working language, defensive purpose, zero-runtime-dependency policy and truthful adoption measures.
- Integrated eleven repository skills, seven agent roles, scoped instructions, contributor templates and three offline-capable utilities.
- 2026-12-08, bootstrap coordinator: ran `python scripts/bootstrap`, `python scripts/check-context` and `python scripts/check-all` successfully. Context validation covered 36 files. Package lint, test and build were explicitly skipped. Live discovery in a fresh trusted Codex session remains unverified.

## Phase 1 handoff (2026-12-08)

- Reviewed npm and PyPI package contracts and release signals. Recorded evidence and uncertainties in docs/research/2026-12-08-ssrf-packages.md.
- Proposed the API, trust boundary, defaults, runtime matrix and verification criteria in DESIGN.md and ADR 0001. Synchronized the architecture, API, threat model, testing strategy, brief and roadmap.
- The original review request was resolved by ADR 0002. Runtime conformance and adapter support require later implementation evidence.
- Hosted repository ownership and publishing identities remain future decisions. Wait for explicit approval before implementing Phase 2.
- Verification: check-all passed context validation (36 files), package commands skipped as scheduled. Local Markdown target files resolved and Git whitespace checks passed.

## Phase 1 amendments (2026-12-08)

Owner approved the revised design. Updated the API, threat model and architecture, recorded ADR 0002, added eight offline translated-address fixtures and a README evidence gate. No production or harness code added. Runtime pinning, decoding and cross-language fixture parity await implementation. Next owner: project maintainer for the separate Phase 2 authorization.
- Verification: check-all passed (36 context files). Lint, tests and build remain scheduled for Phase 2. Parsed all eight fixture IDs and checked their embedded IPv4 classifications offline. No runtime conformance result is claimed.

Owner approved ADR 0003 and Phase 2 implementation. Begin with red tests for fixtures and the strict request option boundary.

## Agent environment sync (2026-12-08)

- Copilot customizations are derived, not canonical: `.agents/skills/` remains the canonical skill source and `.codex/agents/` remains the canonical role source. Existing Codex files and `AGENTS.md` remain unchanged.
- Copilot skills, agents, project instructions, and area-specific instruction files live under `.github/`. Skills are complete copies, including any nested references or assets; agents retain the source instructions and receive a harness-specific tool list.
- Run `python scripts/sync-agent-env` to check generated files. It reports drift without writing. Run `python scripts/sync-agent-env --write` to update missing or changed generated files; it never deletes extra files. `python scripts/check-context` runs this check as part of context validation.
- Keep changes in the canonical sources, then regenerate Copilot copies. Do not edit generated `.github/skills/` or `.github/agents/` copies by hand; review the sync output and include only intended generated files in commits.
- Verification: `python scripts/check-context` passed (36 context files); `python scripts/check-all` passed context validation and skipped lint, tests, and build because their Phase 2 commands remain TBD.
- VS Code documentation confirms Copilot's project locations and nested `AGENTS.md` discovery, but runtime discovery in this installation remains unverified because the VS Code CLI did not report a Copilot extension. Verify the workspace customizations in VS Code before relying on them.

## Phase 2 recovery and progress (2026-12-08)

- Recovered the uncommitted Codex design and TypeScript work on `phase-2-core`. Commits `4c0298f` (approved contract/ADR 0003) and `3e823f1` (TypeScript WIP) preserve the documentation and implementation separately.
- Confirmed `.gitattributes` already specifies `* text=auto eol=lf`; no line-ending rule change was needed. Removed the extra blank lines at EOF in `DESIGN.md` and `docs/ai/API_SPEC.md`.
- Added the initial TypeScript package harness with pinned development-only TypeScript and Node typings. Runtime dependency count remains zero.
- Verification: `python scripts/check-context` passed for 36 files. The initial `node --test` run had 0 passes and 9 failures because the WIP tests import nonexistent `dist/esm` outputs; no behavioral assertion result was established. With the new targeted harness, `npm run test:policy` passed 7/7 checks, including all pure translated-address fixtures. `npm run lint`, `npm run build`, and `npm test` each fail at type resolution because `src/fetch.ts` imports the not-yet-implemented `src/transport.ts`. No transport, ESM/CJS packaging, or runtime compatibility guarantee is claimed.
- Module 1, address parsing and range policy: added regression coverage for alternate IPv4 number forms, IPv6 compression/mapped syntax, binary CIDR boundaries, special-use classifications, and all six RFC 6052 prefix layouts. `npm run test:policy` passed 12/12 checks after the tests were added. The existing recovered parser/policy implementation required no correction for these vectors; this is not yet a full registry-table audit or a transport guarantee.
- Module 2, pure URL validation: added canonicalization, immutability, numeric literal, authority rejection, policy-dimension, and malformed-policy checks. `npm run test:policy` passed 17/17 checks; these assertions perform no network operations. The recovered validator met the tested contract without production changes.
- Module 3, request-option validation: extracted a testable pre-I/O snapshot, rejects every own `headers` property including explicit `undefined`, validates documented keys/types/bounds, and clones policy data. `npm run test:options` passed 5/5 checks. The end-to-end assertion that invalid options cause zero resolver/transport calls is retained in `fetch.test.mjs` and awaits the missing transport dependency before it can run.
- Module 4, DNS snapshot and peer selection: added an injectable resolver boundary, absolute DNS query names, family/address validation, complete answer-set classification, mixed-answer rejection/filtering, deduplication, and literal-address DNS bypass. `npm run test:resolver` passed 4/4 offline cases.
- Module 5, pinned HTTP/TLS transport: added a direct `node:http`/`node:https` transport that connects to the selected IP, preserves the URL hostname for Host and TLS verification/SNI, generates only the five owned request headers, and does not configure proxy behavior. It rejects ambiguous redirects and unsupported content encodings, removes hop-by-hop response headers, decodes gzip/deflate/br incrementally, and enforces the configured decoded-byte limit. TCP connection failures before transmission are the only errors exposed as fallback-eligible. `npm run test:transport` passed 7/7, covering local HTTP, fixed-peer TLS, hostname/IP SAN behavior, SNI, exact headers, all supported encodings, output limits, and TCP refusal. The missing transport/version red state was observed before implementation; afterward `npm run lint`, `npm run build`, and `npm test` passed, with 53/53 package tests. Focused policy/options/resolver/transport suites also passed 17/17, 5/5, 4/4, and 7/7. Corrected the redirect integration test to use documented `maxRedirects: 3` rather than `headers: undefined`, which the approved contract explicitly rejects before DNS. Node 26.14.0 was the runtime tested; Node 22 and 24 remain unverified.
- Module 6, redirect integration and revalidation: added coordinator tests proving a redirect to a new hostname performs a fresh lookup and validated request, private literal targets are rejected before another lookup or request, HTTPS-to-HTTP downgrade is rejected before resolving the next hop, and same-origin redirects consume the configured budget. The local two-hop transport test also observes fresh generated headers on both hosts and confirms a Set-Cookie response is not forwarded as a request cookie. `npm run lint` and `npm run build` passed; `npm test` passed 55/55. Module 5 implementation was committed as `c345c0d`.
- Module 7, deadlines and decoded-body limits: the existing local transport cases verify identity, gzip, deflate, and br at the exact decoded-byte boundary and one byte over. Added tests that abort an in-progress response body and observe the pinned socket close, reject a truncated gzip stream as `RESPONSE_PROTOCOL`, and verify the coordinator's total deadline aborts an active request. The focused fetch/transport run passed 32/32; full `npm run lint`, `npm run build`, and `npm test` passed, with 58/58 package tests. The deadline implementation cancels active request work; cancellation of a native DNS lookup itself remains best-effort, while the existing regression confirms a late DNS result cannot trigger a connection. `python scripts/check-context` passed for 36 files. Node 26.14.0 tested.
- Module 8, typed errors and public API boundary: added a regression proving DNS failures do not expose resolver results, URL paths, or query values through the error message, JSON serialization, or stack. Added runtime parity checks proving ESM and CJS expose the same three supported values (`SafeFetchError`, `safeFetch`, `validateUrl`) and keep the coordinator, transport, and fallback marker internal. `npm run lint`, `npm run build`, and `npm test` passed; 60/60 tests passed. `python scripts/check-context` passed for 36 files. No user-controlled resolver details or input URL components appeared in public DNS error output.
- Next: complete Module 9 by validating ESM/CJS imports, declaration resolution, and the packed archive in isolated consumers. Verify runtime dependency count and package contents, align the Node engine range with the approved 22/24/26 targets, and record any runtime versions unavailable in this environment.
