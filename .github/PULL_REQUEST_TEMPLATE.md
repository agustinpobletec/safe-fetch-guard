## Change and motivation

Link the relevant issue or phase. Describe the behavior or contributor workflow affected.

## Verification

List commands run and their results. Identify checks still pending. For policy changes, cite the fixture IDs and language runners exercised.

## Review

- [ ] The diff stays within the agreed scope and has English documentation where needed.
- [ ] Security-sensitive changes identify the threat, expected behavior and redaction implications.
- [ ] Security tests use offline, documented vectors; no live targets or real credentials are involved.
- [ ] No private keys, secrets, or development/test-only files were added to the published package.
- [ ] Workflow changes keep least-privilege permissions, immutable action pins, and manual release gates.
- [ ] Package changes keep runtime dependencies at zero and pass the packed ESM, CJS, and type checks.
- [ ] Documentation claims link to implementation tests, accepted ADRs, or public references; examples have their CI/test status stated.
- [ ] Relevant design changes link an ADR. Any dependency or permission change has a rationale.
- [ ] The author recorded evidence and unverified checks in docs/ai/STATE.md using docs/ai/DEFINITION_OF_DONE.md as the acceptance criteria.
