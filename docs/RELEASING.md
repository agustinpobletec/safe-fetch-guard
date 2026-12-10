# Releasing the TypeScript package

This document describes a future release procedure. The package has not been published by this workflow, and publishing is not authorized by this document. The owner's steps, in order, are in the [Phase 7 owner checklist](ai/PHASE_7_OWNER_CHECKLIST.md).

## Before a release

1. Confirm that the scoped npm package name and version can be published. `npm view @agustinpobletec/safe-fetch-guard name version --json` returned an ordinary `E404` on 2026-12-09. It does not show whether the name is free or whether the account can access the scope. The unscoped name `safe-fetch-guard` gave a different answer, `Unpublished on 2026-08-04`, and is not used ([ADR 0007](decisions/0007-scoped-npm-package-name.md)).
2. Update the version everywhere. Both packages share one version, and `check-docs` fails unless all of these agree: `packages/ts/package.json`, `packages/ts/package-lock.json`, `packages/ts/src/version.ts`, `packages/py/pyproject.toml`, the `User-Agent` in `packages/py/src/safe_fetch_guard/_transport.py`, `VERSION` in `scripts/verify-python-pack`, and a `CHANGELOG.md` section. Also update the artifact file names in `packages/py/README.md`, which are not checked. Use plain `X.Y.Z`: a pre-release string cannot satisfy both `check-docs` and the Python artifact names.
3. Merge the reviewed change to `main`. Run `python scripts/check-all` and, from `packages/ts`, `npm run verify:pack`. Confirm the CI matrix is green and inspect the archive contents.
4. Confirm the repository is public, GitHub environment `npm-release` is protected with the intended approval rule, and the repository variable `NPM_TRUSTED_PUBLISHING_ENABLED` is set to `true` only for an authorized release. Verify that the npm account or organization controls the `@agustinpobletec` scope.
5. Once the package exists (see the next section), configure a trusted publisher on npm for the exact GitHub owner, repository, workflow filename `release.yml`, and environment `npm-release`, and allow the `npm publish` action. npm's [trusted publisher guide](https://docs.npmjs.com/trusted-publishers/) states that configurations created after 2026-09-03 allow only `npm stage publish` unless direct publishing is also selected, and this workflow runs `npm publish`. Do not create or store a long-lived npm publish token. The same guide requires a first successful publish within two days of creating the configuration; if it expires, delete it and create a new one.

## npm trusted-publisher bootstrap blocker

npm requires a package to already exist on the registry before a trusted publisher can be configured. The lookup described above does not establish whether the scoped name is available or whether the account can access the scope. There is no verified package page or trusted-publisher configuration for this project. The prepared release workflow cannot bootstrap the package or its own OIDC trust relationship.

Do not run the publish workflow, create a placeholder package, or choose a token-based first-publish workaround based on this document. The owner must first verify the package's registry status and explicitly approve a bootstrap procedure. Until then, npm publication and provenance are blocked; no provenance claim applies to a package that has not been published from the public repository through trusted publishing. See npm's [trusted publisher setup](https://docs.npmjs.com/trusted-publishers/) and its [package-exists prerequisite](https://docs.npmjs.com/cli/v11/commands/npm-trust/#prerequisites).

npm's [staged publishing](https://docs.npmjs.com/staged-publishing/) can also start a new package: it publishes a public placeholder, version `0.0.0-stage`, and keeps the staged content private until a maintainer approves it with 2FA. It has not been tried for this project, and creating that placeholder needs the same explicit approval.

## Build and publish

Before tagging, `main` must contain commit `1751947`. The earlier publish step passed the tarball as `release-assets/<name>.tgz`, which npm [reads as a GitHub repository](https://docs.npmjs.com/cli/v11/using-npm/package-spec/); the corrected step passes `./release-assets/<name>.tgz`, and `check-docs` requires that text. On 2026-12-10 `main` was at `4327070` and still had the earlier step. A run uses the [workflow file of its own tag](https://docs.github.com/en/actions/concepts/workflows-and-actions/workflows), so the tagged commit must contain the fix.

1. Push the version tag `vX.Y.Z` for the reviewed `main` commit. The workflow rejects tags whose commit is not reachable from `main`. This workflow has not been run. actionlint 1.7.12 with ShellCheck 0.12.0 reported nothing for it, locally, at `53d7a94`. Its jobs require a public repository; there, the tag-triggered run is written to verify, test and pack the package, generate a CycloneDX SBOM, calculate SHA-256 digests and store the files as a short-lived Actions artifact. A tag push alone does not publish to npm.
2. In GitHub, open **Actions** → **Prepare and publish release** → **Run workflow**. Select the version tag, enter the exact confirmation `PUBLISH vX.Y.Z`, and start the workflow. The publish job is additionally gated to the public `agustinpobletec/safe-fetch-guard` repository, the configured variable, and the `npm-release` environment.
3. Review the environment deployment and approve it manually. The workflow re-verifies the tag and artifact checksums, creates a draft GitHub release, attaches the tarball, SBOM, and digest file, and runs `npm publish` on the verified tarball with `--access public --ignore-scripts`, using npm OIDC trusted publishing. For a public repository and package, npm generates provenance automatically. It marks the GitHub release as published only after the npm command succeeds.
4. Confirm the npm version page and GitHub release. Record the CI run, source commit, tag, artifact checksums, and SBOM with the release evidence. Do not rerun a failed publish blindly: first determine whether npm accepted the version, because npm package name/version pairs cannot be reused after publication.

The release workflow enforces npm CLI 11.5.1 or later, the documented minimum for npm trusted publishing. The repository and trusted-publisher settings must match exactly. A GitHub environment and npm publisher still require maintainer configuration; the workflow file alone does not create those protections.

## Verify provenance as a consumer

In a clean consumer project using a current npm CLI, add the exact package version to the lockfile and run:

```sh
npm audit signatures
```

Confirm that npm reports a verified provenance attestation for `@agustinpobletec/safe-fetch-guard` and that the attested repository, source revision, and workflow match the reviewed release. Treat a missing or invalid attestation as a release failure and do not rely on the package until investigated. Provenance identifies where and how a package was built; it does not prove that the package's code is benign.

The workflow also attaches `SHA256SUMS.txt` and an SBOM to the GitHub release. The checksum file detects mismatches when compared with a separately obtained trusted copy; it is not itself a digital signature. At present, GitHub release attachments and the SBOM do not have a separate signature. npm provenance applies to the npm package publication.

## If a release has a security problem

Stop further releases from the affected workflow, preserve the run and artifact evidence, and coordinate through GitHub Private Vulnerability Reporting once it is enabled. Publish a corrected version rather than trying to reuse an already published version. Do not unpublish or deprecate a package without reviewing npm's current policy and the impact on consumers.

## Releasing the Python package

This is a prepared procedure. Nothing has been published to PyPI and the workflow has never run. actionlint 1.7.12 with ShellCheck 0.12.0 reported nothing for it, locally, at `53d7a94`.

No manual first upload is needed: a PyPI [pending publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/) allows the first upload and creates the project. It does not reserve the name.

`.github/workflows/release-python.yml` starts only from **Run workflow**; no push or tag event triggers it. Its tags use `py-vX.Y.Z`, which does not match the `v*.*.*` trigger of the npm workflow.

1. Set the version in every place listed in step 2 above, merge the reviewed change to `main`, and confirm CI is green.
2. Push the tag `py-vX.Y.Z` for that `main` commit.
3. Open **Actions** → **Prepare and publish Python release** → **Run workflow** and select the tag. With any confirmation text other than `PUBLISH py-vX.Y.Z`, the run only builds, verifies and stores the wheel, sdist, CycloneDX SBOM and checksums.
4. To publish, enter `PUBLISH py-vX.Y.Z` and approve the `pypi-release` environment. The publish job rechecks the file set, checksums and tag commit, then uploads with OIDC trusted publishing. No API token is used.
5. Confirm the PyPI project page and record the run, commit, tag and checksums.

Treat a published version as final. If a run fails during upload, check what PyPI accepted before doing anything else, and do not rebuild and upload the same version again. The SBOM and checksum file are only in the run's `python-release` artifact, which expires after 14 days.
