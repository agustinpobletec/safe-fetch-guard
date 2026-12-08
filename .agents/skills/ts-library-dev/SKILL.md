---
name: ts-library-dev
description: "Implement authorized TypeScript package changes and verify npm packaging. Skip for Python parity, release execution or design-only tasks."
---

# TypeScript package development

1. Read packages/ts/AGENTS.md, API_SPEC.md, ARCHITECTURE.md and the accepted ADRs. Confirm Node engine support and public exports before modifying a package boundary.
2. Keep pure validation separate from resolver and transport effects. Pass the validated address to the connector while retaining the origin identity for TLS and Host. Enforce redirect checks per hop.
3. Use strict types, explicit error codes and zero runtime dependencies. Run the package lint, tests, builds and shared corpus commands defined by the package. Record any missing script.
4. Pack locally, inspect the archive and run import, require and declaration checks against the packed artifact in isolated consumers. Hand off a verified archive manifest for release review.

## Exit criteria

Both module formats and declarations resolve from the archive, policy tests pass and publish actions remain with the release owner.
