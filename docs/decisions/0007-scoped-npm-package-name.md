# ADR 0007: Use the scoped npm package name

- Status: Accepted
- Date: 2026-12-09

## Context

The unscoped `safe-fetch-guard` name was reported by npm as previously unpublished, and its historical `0.1.0` use could not be established. The owner selected `@agustinpobletec/safe-fetch-guard` as the package name. A read-only `npm view` for the scoped name returned a generic E404; npm's response allows both a missing package and insufficient access, so it does not prove availability or scope ownership.

The release workflow derives the tarball name and CycloneDX package URL from package metadata. A local Phase 4 probe already exercised scoped tarball and SBOM naming, but the public registry lookup and actual publication remain unverified.

## Decision

Set the npm package identity to `@agustinpobletec/safe-fetch-guard` in the TypeScript manifest and lockfile. Package verification imports the name from package metadata rather than hard-coding an unscoped name. Keep the GitHub repository and source directory named `safe-fetch-guard`.

Before any release, the maintainer must verify or create access to the npm account/organization and `@agustinpobletec` scope, confirm that the package name and version can be published, and authorize the release separately.

## Alternatives

- Keep the unscoped `safe-fetch-guard` name: rejected because npm reported an unpublished history and the owner explicitly chose the scoped identity.
- Choose another scoped name: rejected because no alternative was requested or verified.

## Consequences

- Consumers install `@agustinpobletec/safe-fetch-guard`; the package remains unpublished until separately authorized.
- Tarball, SBOM, package verification, documentation, and release guidance must use the scoped package identity.
- The E404 response is not a reservation or availability guarantee. npm account/scope access and first-publish prerequisites remain manual.
