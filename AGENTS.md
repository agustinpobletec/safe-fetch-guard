# safe-fetch-guard

Defensive SSRF library: a zero-runtime-dependency TypeScript package (ESM + CJS, Node 22/24/26) and a Python parity port (CPython >=3.11). TypeScript under `packages/ts` is the reference; Python under `packages/py` must match it. Unpublished (0.x).

## Working agreement

- Write code, comments, fixtures and docs in English; use Conventional Commits. Communicate with the owner in Spanish.
- Defensive only: use public documented vectors in isolated offline tests. No scanners, live probes, or fixture-supplied destinations.
- Keep runtime dependencies at zero in both packages; keep dev dependencies few and pinned (TypeScript lockfile is committed).
- Never fabricate adoption metrics (stars, downloads, forks, issues, PRs, dependents).
- Support security and compatibility claims with tests or cited evidence; label proposals provisional; ask about material ambiguities.
- Record significant decisions as numbered ADRs in `docs/decisions/` (use the next free number, check collisions, keep `INDEX.md` ordered).

## Commands (from repository root)

| Purpose | Command |
| --- | --- |
| Setup | `python scripts/bootstrap` (checks toolchain, runs `npm ci` in `packages/ts`) |
| Full gate | `python scripts/check-all` |
| Context / agent env | `python scripts/check-context` |
| Docs, links, snippets | `python scripts/check-docs` |
| Regenerate Copilot files | `python scripts/sync-agent-env --write` |

`check-all` runs context + TypeScript lint/build/test/pack + cross-language fixture parity + docs. It does **not** run Python unit, lint, type or coverage checks. Run package commands from `packages/ts` after `npm ci`.

| TypeScript (in `packages/ts`) | Command |
| --- | --- |
| Lint / build | `npm run lint` / `npm run build` |
| All tests (builds first, enforces coverage gates) | `npm test` |
| One suite | `npm run test:policy` (or `test:options`, `test:resolver`, `test:transport`) |
| One file | `npm run build; node --test test/<name>.test.mjs` |
| Packaged-archive consumer check | `npm run verify:pack` |

Python (`packages/py`, not wired into `check-all`): install pinned dev tools from `packages/py/requirements-dev.txt`, then run `python -m ruff check packages/py/src packages/py/tests`, `python -m mypy` in `packages/py`, `python -m unittest discover -s packages/py/tests` with `PYTHONPATH=packages/py/src` (or the package installed), and use `scripts/check-parity`, `scripts/check-python-coverage <coverage.json>` and `scripts/verify-python-pack`.

## Gotchas

- LF line endings (`.gitattributes`), 2-space indent (4 for Python), final newline, no trailing whitespace. Windows checkouts must not introduce CRLF.
- `.github/copilot-instructions.md`, `.github/instructions/`, `.github/skills/` and `.github/agents/` are generated. Edit canonical `.agents/skills/` and `.codex/agents/`, then run `sync-agent-env --write`; `check-context` fails on drift.
- Adding or removing a skill/role also requires updating the `SKILLS`/`ROLES` lists in `scripts/check-context` and `REQUIRED_SKILLS`/`REQUIRED_AGENTS` in `scripts/sync-agent-env`.
- Root `AGENTS.md` must stay under 150 lines; each skill `SKILL.md` needs YAML `name` (matching its directory) and `description`.
- The TypeScript public package API is exactly `safeFetch`, `validateUrl`, `SafeFetchError` plus types. Python exposes `safe_fetch`, `validate_url`, `SafeFetchError` plus optional `safe_fetch_guard.adapters.requests` and `safe_fetch_guard.adapters.httpx` modules. `validateUrl` is pure (no DNS/network); `safeFetch` owns DNS + transport. Tests inject DNS/transport through internal `runFetch` because `safeFetch` uses real DNS.
- Shared corpus lives in `fixtures/evasion/*.json` and is consumed by both languages; change an expected outcome only with a reviewed ADR and never connect to a fixture-provided destination.
- Do not push, publish, merge or contact external contributors without explicit owner approval. Work one authorized phase at a time.

## Phase and handoff protocol

1. Read `docs/ai/STATE.md`, `ROADMAP.md`, and the applicable directory `AGENTS.md`; confirm the authorized phase. One phase at a time.
2. Make small single-owner changes directly. Delegate bounded independent tasks or reviews when requested; at most three concurrent agent threads. Give each agent phase, objective, allowed paths, evidence, acceptance criteria and dependencies.
3. Agents return changed paths, checks and results, unresolved risks and next owner. Assign disjoint writable paths. The coordinator integrates handoffs and updates STATE after each task, including read-only reviews.
4. At phase exit apply `DEFINITION_OF_DONE.md`, summarize delivered work and remaining limitations, update STATE, then ask exactly “¿Pasamos a la siguiente fase?” and wait for explicit confirmation.

## Routing

All documents below are under `docs/ai/`. Use the directory-level `AGENTS.md` for package, fixture and GitHub-specific rules.

| Task | Read | Skill |
| --- | --- | --- |
| Scope and phase execution | PROJECT_BRIEF.md, ROADMAP.md, STATE.md, DEFINITION_OF_DONE.md | phase-runner |
| Threat analysis | THREAT_MODEL.md, GLOSSARY.md | ssrf-threat-modeling |
| Shared test cases | TESTING_STRATEGY.md, THREAT_MODEL.md | evasion-corpus-builder |
| TypeScript implementation | ARCHITECTURE.md, API_SPEC.md, CONVENTIONS.md | ts-library-dev |
| Python port | API_SPEC.md, TESTING_STRATEGY.md, CONVENTIONS.md | python-port-parity |
| CI and dependency controls | SUPPLY_CHAIN_CHECKLIST.md | supply-chain-hardening |
| Independent diff review | THREAT_MODEL.md, DEFINITION_OF_DONE.md | security-code-review |
| Release preparation | SUPPLY_CHAIN_CHECKLIST.md, DEFINITION_OF_DONE.md | release-management |
| Contributor and user documentation | PROJECT_BRIEF.md, ARCHITECTURE.md, GLOSSARY.md | docs-writer |
| Community contributions | COMMUNITY_PLAYBOOK.md | community-issue-crafter |
| Evidence for design choices | ROADMAP.md, ARCHITECTURE.md | research-notes |
