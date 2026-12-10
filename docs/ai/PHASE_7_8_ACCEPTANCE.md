# Phase 7 and 8 acceptance criteria

Working checklist for the phases after the Python port. It expands the exit criteria in [ROADMAP.md](ROADMAP.md) and the release row of [DEFINITION_OF_DONE.md](DEFINITION_OF_DONE.md). It authorizes nothing: each phase still needs the owner's confirmation.

## Phase 7: release and community

Current state: [PHASE_7_ARTIFACTS.md](PHASE_7_ARTIFACTS.md). Owner steps: [PHASE_7_OWNER_CHECKLIST.md](PHASE_7_OWNER_CHECKLIST.md).

| Criterion | Evidence required | Who |
| --- | --- | --- |
| Phase 6 is on `main` | Merge commit and green hosted CI, including the Python matrix | Owner authorizes push and merge |
| Python workflow results are real | Hosted runs for each supported interpreter, recorded in STATE.md | Agent, after push |
| Repository is public and protected | The steps in [MAINTAINER_SETUP.md](../MAINTAINER_SETUP.md) are done and checked | Owner |
| Private vulnerability reporting works | Setting enabled; SECURITY.md updated to match | Owner, then agent |
| Conduct reporting contact exists | Placeholder in CODE_OF_CONDUCT.md replaced | Owner |
| Package names are usable | npm scope ownership confirmed; PyPI project name confirmed | Owner |
| npm first publication has an approved procedure | The bootstrap blocker in [RELEASING.md](../RELEASING.md) is resolved | Owner |
| Versions and changelog agree | Same version in manifests, `version.ts`, tags and CHANGELOG.md | Agent |
| Artifacts are verified | `npm run verify:pack` and `scripts/verify-python-pack` pass on the release commit | Workflow |
| Release evidence exists | npm provenance, PyPI attestations, SBOM and checksums recorded | Agent verifies after publication |
| Registry installation works | Clean install and import from npm and PyPI | Agent, after publication |
| Announcement and issues are approved | Drafts in `docs/community/` re-checked against the release commit | Owner |

Both release workflows are written to produce a CycloneDX SBOM that records the SHA-256 of the published files; neither has run yet. Development tools are installed with `--require-hashes`. Remaining gap: pip's isolated build of a source-only dependency fetches its build requirements without hash checking.

## Phase 8: maintenance

| Criterion | Evidence required |
| --- | --- |
| Triage cadence is set | Named owner and interval; each cycle recorded in STATE.md |
| Security reports have a response record | Acknowledgement within the 10 business days stated in SECURITY.md |
| Dependency updates are reviewed | Each update pull request merged or closed with a reason |
| Address tables are current | IANA special-purpose registries compared with the tables in both packages, with the date of comparison |
| Runtime support matches reality | Node.js and CPython versions in manifests and CI match supported releases |
| Test certificates are valid | Expiry date of the committed test pair checked |
| Regressions are covered | Each confirmed defect gets a failing test in the affected language, and a shared fixture when the decision is language neutral |
| Adoption is measured honestly | Source, date and limits stated; no invented figures |

Each cycle ends with completed actions, open risks and the next review date.

## Deferred: request header allowlist (v1.x candidate)

Not started. It would relax a tested control, so it needs its own ADR and security review first. Minimum acceptance: an explicit list of permitted names, strict value validation against injection, the same rule per redirect hop, no credential headers, and parity in both languages.
