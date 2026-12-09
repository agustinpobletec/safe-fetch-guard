# ADR 0006: Release authorization and private-repository gates

- Status: Accepted for Phase 4 preparation; publication remains unauthorized.
- Date: 2026-12-09

## Context

The package must remain unpublished during this phase. The repository is private, while npm provenance, GitHub security analysis features, environment approvals, and Scorecard publication have different visibility and plan requirements. Tag pushes must not accidentally publish a package or grant write-capable credentials to build and test steps.

## Decision

- Tag pushes and manual dispatches may build and verify release artifacts, but only a manual dispatch against a version tag can enter the publish job.
- The publish job requires the exact repository and owner, a public repository, an exact `PUBLISH <tag>` confirmation, and the manually configured `NPM_TRUSTED_PUBLISHING_ENABLED=true` repository variable.
- Publication uses the `npm-release` environment, short-lived npm trusted publishing through OIDC, a draft GitHub release, and narrowly scoped `contents: write` and `id-token: write` permissions. The draft becomes public only after npm publication succeeds.
- CodeQL and dependency review stay skipped on this private repository unless their workflow is deliberately adapted after GitHub Code Security is enabled. Scorecard analysis can run privately only when its explicit GHAS repository variable is enabled; private results are not published to the public Scorecard service.

## Alternatives considered

- Publishing automatically on tag push: rejected because a tag alone is not explicit release authorization.
- Using a long-lived npm token secret: rejected in favor of OIDC trusted publishing.
- Running GitHub security features unconditionally on a private repository: rejected because support depends on repository visibility and plan entitlements.

## Consequences

- The release workflow cannot publish while the repository is private, the authorization variable is unset, or the manual confirmation is absent.
- A repository administrator must create and protect the `npm-release` environment and configure npm's trusted publisher after the package exists. Required environment reviewers for private repositories depend on the GitHub plan.
- Because `safe-fetch-guard` is currently reported by npm as unpublished, its historical package/version record and current reclaimability must be confirmed before a first release. No package name or version is changed by this ADR.
