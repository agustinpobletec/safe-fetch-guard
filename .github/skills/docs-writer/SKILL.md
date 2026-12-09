---
name: docs-writer
description: "Write README, integration guides or contributor architecture documentation. Skip for product implementation or release publishing."
---

# Developer documentation

1. Identify reader, task and supported runtime. Read PROJECT_BRIEF.md, API_SPEC.md, ARCHITECTURE.md and the implementation evidence for the version described.
2. Write a minimal example using an inert example domain and document policy failures with stable public error codes. Explain what pure validation checks and what the transport enforces.
3. Include relevant deployment assumptions, optional adapters and residual risks. Label proposed APIs and future features as drafts until verified.
4. Run examples when the implementation exists, or label examples as illustrative. Verify referenced files, documented defaults and commands against the intended release.

## Exit criteria

A reader can identify prerequisites, complete the described integration and understand each evidenced security guarantee.

Before adding a competitor comparison to README, check the verification register in docs/research/2026-12-08-ssrf-packages.md. Omit unresolved behavior until a versioned code test establishes it.
