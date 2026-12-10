# Architecture decision records

Reserve the next available four-digit sequence on the current branch and use NNNN-short-title.md. Check for collisions before merge. Keep the index in sequence order.

Each record names its status, date, owner, decision, alternatives considered, security and compatibility consequences, and verification plan. Link superseding records in both directions. Keep accepted records as historical evidence.

- [0001 Own the complete outbound request](0001-v1-request-boundary.md) (accepted as amended)
- [0002 Network policy and limits](0002-network-policy-and-limits.md) (accepted)
- [0003 Caller headers and Phase 2 option limits](0003-phase-two-request-options.md) (accepted)
- [0004 Keep Copilot customizations derived from Codex sources](0004-agent-environment-sync.md) (accepted)
- [0005 Strip upstream Content-Length from returned responses](0005-response-content-length.md) (accepted)
- [0006 Release authorization and private-repository gates](0006-release-authorization-and-private-repository-gates.md) (accepted for Phase 4 preparation; publication remains unauthorized)
- [0007 Scoped npm package name](0007-scoped-npm-package-name.md) (accepted)
- [0008 Syntax-check standalone framework examples](0008-isolated-integration-examples.md) (accepted)
- [0009 Python core and optional requests/httpx adapters](0009-python-core-and-parity.md) (accepted for Phase 6)
- [0010 Compile with TypeScript 7](0010-typescript-7-toolchain.md) (accepted)
- [0011 Parity rules tightened after the adversarial review](0011-parity-tightening-after-review.md) (accepted)
- [0012 Python rejects internationalized labels it cannot verify](0012-python-rejects-unverified-idn-labels.md) (accepted)
