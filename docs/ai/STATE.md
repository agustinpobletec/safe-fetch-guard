# Project state

Last updated: 2026-12-09

## Current phase

Phase 3 is closed on `main` after the owner accepted the green `phase-3-tests` matrix as validation for Phases 2 and 3. The branch diff received an independent read-only review with no critical or high findings. Phase 4 is authorized and active on `phase-4-supply-chain`.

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
- Module 9, dual build and package archive: the package metadata and lockfile now restrict supported engines to `^22 || ^24 || ^26`. `npm pack --dry-run` listed 56 package files (ESM/CJS JavaScript, source maps, declarations and metadata; 20,999 compressed bytes). An actual local archive was installed offline into a temporary consumer; ESM import, CJS require, and separate NodeNext `.mts`/`.cts` declaration consumers passed, including a compile-time rejection for caller-supplied headers. Temporary archive and consumer files were removed. `npm ls --omit=dev --all` reported an empty production dependency tree. Final `npm run lint`, `npm run build`, and `npm test` passed (60/60); `python scripts/check-context` passed for 36 files. The only installed runtime exercised was Node 26.14.0; Node 22 and 24 remain unverified.
- Independent Phase 2 security review (2026-12-08): the read-only reviewer examined the complete diff from base `4a0e4ffb4758c7cb0bc963048ac3c22b5b75efc` through `360313176f720f1cb7b61dd7caff0ca1b2ba0231`, including the threat model, API spec, ADRs, source and tests. No critical or high findings. One low finding remains documented and unmodified: `packages/ts/src/transport.ts` retains `Content-Length` on identity responses, while compressed responses strip it; the reviewer recommends removing it consistently and adding an offline assertion. The existing identity test does not assert header removal. Per the review gate, this low finding is reported for maintainer disposition rather than expanded into a code change. Residual coverage gaps: Node 22/24 runtime validation, proxy opt-in behavior, DNS cancellation across resolver implementations, duplicate/malformed Content-Length behavior and coverage percentages. The reviewer made no edits or test runs; final lint/build/tests and context checks above passed before review.
- Phase 2 implementation and review are complete on `phase-2-core`; no merge or push was performed. Next owner: project maintainer to disposition the low response-header finding and explicitly authorize any phase transition. Phase 3 remains pending confirmation.

## Phase 3 entry baseline (2026-12-08)

- Owner authorized Phase 3. Created `phase-3-tests` from `phase-2-core` at `c14f1d2`; the worktree was clean before branching. No push or merge.
- Baseline on Node 26.14.0 / npm 11.21.3: `npm run lint` passed, `npm run build` passed, `npm test` passed 60/60, and `python scripts/check-context` passed for 36 files. The baseline test command does not yet enforce or report coverage.
- The Phase 2 review's low identity `Content-Length` observation remains open for the authorized Phase 3 response-header decision. Node 22/24 have not been available for local verification.

## Phase 3 debt closure (2026-12-08)

- Test certificate audit: the committed pair originally covered 2020-01-01 through 2040-01-01 UTC, leaving 4,770 days. TLS verification uses the real system clock, but tests do not assert a specific date. Added `packages/ts/test/certs/README.md` and the dependency-free `scripts/generate-test-certificate`; regenerated the pair for a 100-year validity interval (through 2126-11-15 UTC) with SANs for `fixture.example` and `127.0.0.1`. The README marks the unencrypted PEM key test-only and warns that generic secret scanners can flag it. A correct system clock remains inherently required by real certificate validation.
- Resolved the low `Content-Length` review finding via accepted ADR 0005: always strip the upstream length, including identity responses. Added an assertion that first failed against the Phase 2 behavior, then passed after the transport fix. The focused transport suite passed 9/9.
- Connected `scripts/check-all` to context validation, package lint, build and test. `python scripts/check-all` passed end-to-end on Windows; `npm test` passed 60/60. No runtime dependencies added.
- Next: implement the language-neutral corpus runner and expand public documented evasion cases, then add deterministic IP parser properties and transport-control regression/mutation evidence.

## Phase 3 corpus block (2026-12-08)

- Expanded the neutral corpus from eight to 35 cases, covering URL authority and parser differentials, IDNs, numeric IPv4 spellings, localhost names, IPv6 scope IDs, schemes, ports, translated addresses and documented AWS, Google Cloud and Azure metadata addresses. Each case has a stable ID, category, expected outcome and a public specification or provider reference.
- Added one TypeScript corpus runner that checks every case through `validateUrl` and the production request coordinator (`runFetch`) with injected DNS and request doubles. It asserts duplicate IDs, stable error codes, no DNS or connector calls for pure rejections, and never opens a fixture-provided destination. `runFetch` is used because the public `safeFetch` intentionally owns real DNS and cannot take a test resolver.
- Verification: all 35 corpus cases passed in the full package run (included in the current 117 passing tests). Python fixture parity remains pending for Phase 6.

## Phase 3 parser properties (2026-12-08)

- Added deterministic parser properties using a local xorshift generator with recorded seed `0x5eedc0de`; generated inputs cover 256 IPv4 and 256 IPv6 values plus 256 arbitrary parser strings and non-string values.
- The properties compare decimal, hexadecimal, abbreviated, mapped and NAT64 spellings, classification equality, canonical format/parse round trips and `node:net` `isIP` results. No property-testing dependency was added.
- Verification: included in the full suite, with all 117 tests passing and no runtime dependency changes.

## Phase 3 transport evidence (2026-12-08)

- Added local-server regressions for connected peer, exact per-hop headers and credential absence, HTTP response coding and header edge cases, decompression limits, header-size limits, slow-byte deadlines, HEAD/bodyless responses, early TCP fallback versus post-request failure, TLS name/SNI and trust, protocol upgrades, abort races, and ignored proxy environment variables.
- Eight focused security-control mutations were each reverted after their targeted assertion failed. The complete control-to-test table is recorded in the final follow-up below.
- No live target or fixture-provided destination is contacted; transport tests use loopback servers and corpus tests use injected resolver/connector doubles.

## Phase 3 coverage and archive verification (2026-12-08)

- `npm test` uses Node's built-in coverage reporter over production ESM output and fails below 95% lines, branches, or functions. No coverage dependency or exclusion was added. The latest `python scripts/check-all` run passed 126/126 tests with 100.00% lines, 96.40% branches, and 98.73% functions.
- `transport.js` remains below 95% branch coverage (89.34–90.08% across the final runs); `fetch.js` is at 95.92%. `ip.js` has 92.86% function coverage. All modules have 100% line coverage. The requested 97% global branch margin is not met; no source is excluded or threshold waived.
- Added an offline tarball consumer check for ESM import, CJS require, ESM/CJS TypeScript declarations and the compile-time `headers` rejection. It passed against all 56 packed files; no runtime dependency was added.

## Phase 3 CI configuration (2026-12-08)

- Added `.github/workflows/ci.yml` with Node 22/24/26 on Ubuntu and Node 26 on Windows, locked `npm ci --ignore-scripts`, lint, dual build, coverage-gated tests, offline tarball verification and context validation. Workflow permissions are read-only (`contents: read`), with no secrets, `pull_request_target`, or privileged follow-up job; concurrency cancels superseded runs and each job has a timeout.
- Pinned checkout v4.2.2 (`11bd71901bbe5b1630ceea73d27597364c9af683`), setup-node v4.4.0 (`49933ea5288caeca8642d1e84afbd3f7d6820020`) and setup-python v5.6.0 (`a26af69be951a213d495a4c3e4e4022e16d87065`) using commit refs resolved from the official GitHub API tag endpoints.
- Local YAML tooling was unavailable (`actionlint`, PyYAML and a Ruby YAML parser were not installed), so the workflow received a manual syntax and permission review. Hosted CI has not run because the branch was not pushed; Node 22/24 remain unverified locally. Tests use loopback servers and injected DNS, but GitHub-hosted egress is not OS-firewalled.
- `python scripts/check-context`, `python scripts/check-all`, package lint/build/tests, coverage thresholds and tarball verification passed locally on Windows with Node 26.14.0. An independent read-only security review was requested; its result and follow-up are recorded below. Ask the owner before any push or Phase 4 transition.

## Phase 3 final verification follow-up (2026-12-08)

- Added local coverage for offline `safeFetch` rejection and success using child-process DNS/transport stubs, invalid policy structures and parser errors, malformed parser inputs, unknown transport errors, truncated identity responses, the permitted non-default connector port, HTTP-to-HTTPS redirects, real cross-origin credential stripping, and both sides of the response-header size boundary. The stubs prevent DNS and transport network access. The suite now passes 126/126 tests.
- Latest package coverage on Windows with Node 26.14.0: 100.00% lines, 96.40% branches, and 98.73% functions; `python scripts/check-all` passed with these figures and 126 tests. Per-module branch coverage: `fetch.js` 95.92%, `policy.js` 98.53%, and `transport.js` 89.34–90.08%; `ip.js` function coverage is 92.86%. All other modules are 100% on the reported metrics. No source was excluded. The 97% branch target is still unmet; residual counters include defensive branches not emitted by an unmodified Node `IncomingMessage` (non-Buffer chunks, absent status fields, and an empty URL pathname), plus abort/finalization races not reproducibly injectable through the public transport. The truncation tests verify the safe protocol error at the public boundary, even though Node may terminate the stream before the final completeness fallback executes.
- The complete `phase-2-core...HEAD` diff was reviewed independently in parser/resolver, transport, and tests/corpus/CI areas. No critical or high findings remain. The previously reported low gaps around exact fixture destinations/peers, real cross-origin credential handling, permitted non-default ports, and header-size boundaries were addressed by the corresponding tests. The review did not make edits.
- A supplemental read-only review of the updated tests found a low parser-property weakness: randomly generated strings were checked only for typed exceptions, without asserting rejection of malformed addresses. Added explicit deterministic malformed IPv4/IPv6/scope vectors to `packages/ts/test/ip.property.test.mjs`; the final check-all run passed. That supplemental reviewer could not access Git diff/status, so it is not counted as a complete review of the current worktree. The earlier area reviews covered the complete committed diff; current unstaged changes were also inspected by the coordinator. The recommendation to gate branch coverage per module remains unimplemented; transport coverage is still recorded above.
- Mutation evidence (each mutation was temporary, its named test failed, and the mutation was reverted):

  | Control | Temporary mutation | Failing test |
  | --- | --- | --- |
  | Blocked address ranges | Removed `169.254.0.0/16` from the blocked table | `aws-imds-ipv4: validator and isolated transport` |
  | TLS hostname verification | Set `rejectUnauthorized` to `false` | `TLS pins the peer while authenticating DNS names and IP SANs; only DNS sends SNI` |
  | Pinned peer address | Changed the expected loopback peer from `127.0.0.1` to `127.0.0.2` | `each pinned HTTP hop sends exactly five owned headers` |
  | HTTPS-to-HTTP downgrade rejection | Made the downgrade guard unreachable | `downgrade before second lookup; same-origin redirects consume budget` |
  | Redirect credential isolation | Added a fixed `Cookie` header to the transport | `runFetch does not forward response credentials across origins` |
  | Decompressed response limit | Relaxed the temporary byte maximum by a factor of 4096 | `gzip: high-ratio decompression is stopped at the decoded-byte limit` |
  | Caller-supplied headers rejection | Disabled the runtime property rejection | `rejects every present headers property, even when its value is undefined` |
  | Mixed DNS answer policy | Made the default rejection branch unreachable | `rejects mixed DNS answers by default and filters only approved peers on request` |

- Workflow triggers in `.github/workflows/ci.yml` are `push` on all branches, `pull_request` with no base-branch filter, and `workflow_dispatch`. The private repository should therefore start the workflow on PR creation when Actions is enabled and the workflow exists on the relevant branch.
- The pinned action refs were verified through the official GitHub API as commit objects: checkout `11bd71901bbe5b1630ceea73d27597364c9af683` (v4.2.2), setup-node `49933ea5288caeca8642d1e84afbd3f7d6820020` (v4.4.0), and setup-python `a26af69be951a213d495a4c3e4e4022e16d87065` (v5.6.0). Latest releases observed in that verification were checkout v7.0.1, setup-node v7.2.0, and setup-python v7.1.0; the verified pins were retained.
- The Phase 3 push CI and matrix results are recorded in the following hosted CI section. Node 22/24 have now been verified by hosted Ubuntu jobs. Workflow tests use injected DNS and loopback servers; repository changes cannot guarantee an OS-level egress restriction on hosted runners.
- The owner chose a local merge without a PR after accepting `phase-3-tests` CI as validation for Phases 2 and 3. The PR-triggered workflow was therefore not run.

## Phase 3 hosted CI verification (2026-12-08)

- The push-triggered workflow run [48204603136](https://github.com/agustinpobletec/safe-fetch-guard/actions/runs/48204603136) for `phase-3-tests` at `ba714ae6eb0f9bcc498aef765fc01278b60553d7` completed successfully. All four expected jobs passed: Node 22, 24 and 26 on `ubuntu-latest`, plus Node 26 on `windows-latest`. Each job completed locked installation, lint, ESM/CJS build, tests with coverage, tarball verification and context validation.
- The Node 22 job log confirms 126/126 tests passed, with 100.00% lines, 96.40% branches and 98.73% functions; the tarball and context checks also passed. This is hosted evidence for Node 22/24, which were unavailable locally. The 97% branch target remains unmet.
- Yellow workflow annotation: the pinned `actions/checkout`, `actions/setup-node` and `actions/setup-python` revisions target the deprecated Node.js 20 runtime and GitHub forced them onto Node.js 24. This is non-blocking and needs an approved, verified action update in Phase 4. The Node 22 log also shows a Punycode deprecation warning and a non-blocking npm cache-save contention between matrix jobs.
- No workflow run exists for `phase-2-core`. The branch points to `c14f1d2`, where `.github/workflows/ci.yml` is absent, so its earlier push could not trigger this workflow. The owner explicitly accepted the complete green `phase-3-tests` matrix as validation for both phases.
- Before merging, the root file `git` was shown to the owner as empty and zero bytes; it was removed with the owner's explicit authorization.

## Phase 3 closure and main CI (2026-12-09)

- Created local merge commit `d393b8dd3eaffbd6a975f076dc8d8ea786f3b84f` (`merge: phases 1-3 (core, tests and CI)`) on `main` using `--no-ff`; no conflicts occurred.
- `python scripts/check-all` passed on the merged `main`: context validation, lint, ESM/CJS build and all 126 tests. Coverage was 100.00% lines, 96.19% branches and 98.73% functions; all configured 95% gates passed. The separate 97% branch margin remains unmet, with the known residuals documented above.
- Pushed `main` to `origin`. A fetch confirmed local `main` and `origin/main` both point to `d393b8dd3eaffbd6a975f076dc8d8ea786f3b84f`, with a clean worktree.
- Hosted CI run [48223503684](https://github.com/agustinpobletec/safe-fetch-guard/actions/runs/48223503684) for that `main` commit completed successfully across all four jobs: Node 22, 24 and 26 on Ubuntu, plus Node 26 on Windows. Lint, builds, tests, archive verification and context validation passed in the matrix.
- Created `phase-4-supply-chain` from the verified `main` commit. Phase 4 is in progress; next owner is the coordinating agent.
