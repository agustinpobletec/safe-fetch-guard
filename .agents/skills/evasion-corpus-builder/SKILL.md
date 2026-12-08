---
name: evasion-corpus-builder
description: "Add public documented defensive fixtures or check shared TS/Python outcomes. Skip for private targets, scanners or payload discovery."
---

# Shared corpus maintenance

1. Read fixtures/evasion/AGENTS.md and the fixture contract in references/fixture-contract.md. Cross-check the governing API specification and any approved schema ADR.
2. Cite the primary reference and section that documents the representation. Derive a minimal, synthetic offline case with a stable ID and a policy outcome; keep real credentials and infrastructure out of fixtures.
3. Check unique IDs, JSON shape and category coverage. Parse with both harnesses when available. Compare policy outcome, normalized representation when specified and stable error code.
4. Record harness versions and differences. If a harness is pending, list that result as pending. Open a design question when policy semantics differ before changing expectations.

## Exit criteria

The case has a source, deterministic expected fields and independently recorded harness results or a named parity gap.
