# safe-fetch-guard

Protect applications that fetch user-supplied URLs against SSRF.
Deliver a zero-runtime-dependency TypeScript library for ESM and CJS.
Port the same semantics to Python and earn adoption through verified security and useful integrations.

## Working agreement

- Write code, comments, fixtures, and documentation in English. Communicate with the owner in Spanish.
- Defensive work only. Use documented public vectors to check rejection and regression behavior in isolated tests. Scanners and offensive tools are prohibited.
- Never inflate stars, downloads, forks, issues, PRs, or dependent counts through fake accounts, artificial traffic, or filler contributions.
- Keep runtime dependencies at zero. Optional Python adapters use caller-installed transports. Minimize and pin development dependencies.
- Ask about material ambiguities before assuming. Correct mistakes in earlier plans and notify the owner. Support security and compatibility claims with tests or references. Label proposals as provisional.
- Record significant design decisions in numbered ADRs under `docs/decisions/` with alternatives, rationale, consequences, and status.

## Commands from repository root

| Operation | Command |
| --- | --- |
| Environment setup | `python scripts/bootstrap` |
| Context validation | `python scripts/check-context` |
| Available checks | `python scripts/check-all` |
| Package setup / lint / test / build | TBD in Phase 2 |

GitHub CLI or the GitHub connector is optional. Local checks require neither. Obtain explicit approval before pushing, publishing, or contacting external contributors on the owner's behalf.

## Phase and handoff protocol

1. Read STATE and ROADMAP, confirm the authorized phase and read the applicable directory instructions. Work on one phase at a time.
2. Work directly on small, single-owner changes. Delegate independent bounded tasks or independent review when requested. Use at most three concurrent agent threads. Give each agent a phase, objective, allowed paths, evidence, acceptance criteria, and any dependencies.
3. Agents return changed paths, checks and results, unresolved risks, and next owner. Assign disjoint writable paths. The coordinating agent integrates handoffs, records them in STATE, and updates STATE after each task, including read-only reviews.
4. At phase exit apply DEFINITION_OF_DONE, summarize delivered work and remaining limitations, update STATE, and ask exactly “¿Pasamos a la siguiente fase?” Wait for explicit confirmation.

## Routing

All documents below are under `docs/ai/`. Use the directory-level AGENTS.md for package, fixture, and GitHub-specific rules.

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
