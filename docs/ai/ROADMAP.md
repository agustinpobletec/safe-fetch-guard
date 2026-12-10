# Roadmap

The owner's principal plan defines these gates. Run one approved phase at a time. The bootstrap precedes Phase 1.

| Phase | Objective | Deliverables | Exit criterion |
| --- | --- | --- | --- |
| 1. Research and design | Define the URL, DNS and transport trust boundaries | Sourced research notes, threat model, API contract and numbered ADRs | Owner reviews design, limits and viable pinning strategy |
| 2. TypeScript core | Implement validated URL handling and pinned HTTP transport | Strict TS package, ESM/CJS outputs, declarations and canonical commands | Public API builds in both module formats and representative acceptance checks pass |
| 3. Testing | Verify security invariants and regressions | Shared corpus, property tests, deterministic DNS and transport suites, GitHub Actions runtime matrix with lint, tests and coverage report | Invariants pass and agreed coverage metrics meet 95% minimum |
| 4. Supply chain | Harden changes, builds and artifacts | CI controls, scanning, update policy, provenance and settings evidence | Checklist has evidence or owner-reviewed exceptions |
| 5. Documentation | Enable safe integration and contribution | README, usage guides, limitations, architecture and contributor guidance | Examples validated against shipped interfaces and reviewed |
| 6. Python port | Reproduce the approved semantics | Python package and optional integrations for requests and httpx | Shared fixtures, package installation and adapter transport checks pass |
| 7. Release and community | Deliver verifiable artifacts and onboard genuine contributors | Approved packages, signed release evidence, announcement drafts and scoped issues | Owner authorizes publication and published outputs are verified |
| 8. Maintenance | Sustain trust and compatibility | Triage cadence, dependency reviews, regression reports and adoption measurements | Each maintenance cycle records completed actions, open risks and next review |

Detailed criteria for Phases 7 and 8 are in [PHASE_7_8_ACCEPTANCE.md](PHASE_7_8_ACCEPTANCE.md).

At every exit, record delivered artifacts and verification in STATE.md, then ask the owner for explicit confirmation before advancing.

v1.x candidate: allowlisted request headers (Accept, Accept-Language and validated User-Agent). Requires its own ADR and security review.

Done: TypeScript 7 compatibility was reviewed and adopted; see [ADR 0010](../decisions/0010-typescript-7-toolchain.md).

v1.x candidate: Python acceptance of every `xn--` label the reference accepts ([ADR 0012](../decisions/0012-python-rejects-unverified-idn-labels.md)). Requires IDNA 2008 test vectors, no runtime dependency and a new ADR.
