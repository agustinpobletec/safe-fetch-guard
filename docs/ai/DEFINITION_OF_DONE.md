# Definition of done

Apply the current phase gate and the rows relevant to the deliverable. Record commands, observed outcomes and any unverified claims in STATE.md before handoff.

| Deliverable | Required evidence |
| --- | --- |
| Code | Public entry points meet the agreed contract, strict type checks and builds pass, resource cleanup and redaction are exercised, runtime dependency policy holds, relevant design changes have ADRs. |
| Tests | Assertions demonstrate the intended invariant, run deterministically, cover failures and boundaries, use documented offline vectors and meet the agreed coverage and parity gates. |
| Documentation | Examples and commands match the version in scope, claims link to evidence, limitations are explicit and planned features are clearly marked. |
| Release | Approved version, changelog and compatibility notes agree with the artifacts. Verify package contents, signatures, provenance, SBOM and registry installation. Record owner authorization for publication. |

An unavailable check remains pending with its reason and owner. A skipped or placeholder command cannot establish a passing build, test or release gate.
