---
name: supply-chain-hardening
description: "Implement approved CI and supply-chain controls or audit workflow permissions. Skip for feature code and release publication."
---

# Supply-chain hardening

1. Read SUPPLY_CHAIN_CHECKLIST.md. Inventory workflow triggers, token permissions, third-party actions, reusable workflows, registries and protected environments.
2. Use references/workflow-template.md as a starting point. Resolve each action to the reviewed full upstream commit SHA. Set read-only permissions per ordinary job and separate trusted release privileges.
3. Review fork events and untrusted expressions. Keep user-controlled text out of inline shell. Do not give untrusted code credentials, write tokens or a privileged follow-up job.
4. Check workflow syntax, dependency updates, Scorecard evidence, SBOM, provenance and release verification. Distinguish repository changes from hosting controls that require an administrator.

## Exit criteria

Each control has reviewed evidence, scope and a status. Pending administrative controls have named follow-up actions.
