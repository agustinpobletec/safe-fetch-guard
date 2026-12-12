# Releasing the TypeScript package

This document describes a future release procedure. The package has not been published by this workflow, and publishing is not authorized by this document. The owner's steps, in order, are in the [Phase 7 owner checklist](ai/PHASE_7_OWNER_CHECKLIST.md).

## Before a release

1. Confirm that the scoped npm package name and version can be published. A public registry metadata lookup returned 404 for `@agustinpobletec/safe-fetch-guard` on 2026-12-12. This does not show whether the name is free or whether the account can access the scope. The unscoped name `safe-fetch-guard` is not used ([ADR 0007](decisions/0007-scoped-npm-package-name.md)). PyPI metadata for `safe-fetch-guard` also returned 404 on 2026-12-12; neither lookup reserves a name.
2. Update the version everywhere. Both packages share one version, and `check-docs` fails unless all of these agree: `packages/ts/package.json`, `packages/ts/package-lock.json`, `packages/ts/src/version.ts`, `packages/py/pyproject.toml`, the `User-Agent` in `packages/py/src/safe_fetch_guard/_transport.py`, `VERSION` in `scripts/verify-python-pack`, and a `CHANGELOG.md` section. Also update the artifact file names in `packages/py/README.md`, which are not checked. Use plain `X.Y.Z`: a pre-release string cannot satisfy both `check-docs` and the Python artifact names.
3. The sanitized 0.1.0 candidate is on `main` at `62a999b`; CI #43 and #45 passed for that exact commit. Commit `b6137aa` on `phase-6-integrate` includes PC-03 and CI-09; the corrected Python wheel and sdist passed clean offline installation checks. Evidence commit `02da915` passed CI #60, and its docs-only descendant `c62ea53` passed all 11 CI #61 jobs. Verify CI for the exact branch head selected for integration. Integration still requires owner approval. For the final approved `main` commit, run `python scripts/check-all`, Python Ruff/mypy/unit/coverage/parity checks and `scripts/verify-python-pack`. Inspect the artifacts.
4. Confirm the repository is public, GitHub environment `npm-release` is protected with the intended approval rule, and the repository variable `NPM_TRUSTED_PUBLISHING_ENABLED` is set to `true` only for an authorized release. Verify that the npm account or organization controls the `@agustinpobletec` scope.
5. Once the package exists, configure an npm [trusted publisher](https://docs.npmjs.com/trusted-publishers/) with GitHub Actions; owner `agustinpobletec`; repository `safe-fetch-guard`; workflow filename `release.yml`; environment `npm-release`; and the explicit `npm publish` allowed action. New configurations default to staged publishing, so directly select `npm publish` for this protected workflow. Do not create a long-lived npm publish token. The publisher must complete a successful publish within two days or it expires; create it when the public release is ready.

## npm trusted-publisher bootstrap

npm requires an existing package before you can configure its trusted publisher. A new package can be created by [staged publishing](https://docs.npmjs.com/staged-publishing/), but the first staged upload creates a public placeholder version `0.0.0-stage`; the staged version remains private until approval. The public placeholder and temporary stage need explicit owner approval before any command is run.

The prepared local bootstrap is `dist/npm-bootstrap/agustinpobletec-safe-fetch-guard-0.1.0-bootstrap.0.tgz`, SHA-256 `a312d9b4c21edf00219972c0f6df9432630511cde553e426d659c7eb6bf0ad79`. It contains only a warning README and a package manifest for `@agustinpobletec/safe-fetch-guard@0.1.0-bootstrap.0`; it contains no product code. If authorized, first sign in to npm with `npm login --auth-type=web`, confirm `npm whoami` returns the expected account, verify that account controls the scope, and verify 2FA is enabled. From the repository root run:

```sh
npm stage publish ./dist/npm-bootstrap/agustinpobletec-safe-fetch-guard-0.1.0-bootstrap.0.tgz --tag bootstrap --access public
```

This stages only `0.1.0-bootstrap.0`; do not approve it. Record its stage ID, verify that npm created the public `0.0.0-stage` placeholder, then use `npm stage reject <stage-id>` with 2FA to remove the private temporary version and free its version slot. Check the public package and staging list again before configuring trusted publishing. If the placeholder is missing or the stage command reports an ambiguous result, stop and inspect registry state before retrying. npm documents that stage submission does not require a 2FA prompt, while stage approval/rejection requires an interactive 2FA challenge; account 2FA is a prerequisite. The installed CLI must be npm 11.15.0 or later with Node 22.14.0 or later.

After the placeholder exists and the temporary stage is rejected, configure the exact OIDC publisher above. The final `0.1.0` must be published only by the protected GitHub workflow from the reviewed public repository. That direct npm publish uses OIDC and automatically creates npm provenance for a public repository/package. The temporary bootstrap has no Safe Fetch Guard code and is not the product release.

## Build and publish

Before tagging, `main` must contain the verified release commit and the fixed npm tarball path `./release-assets/<name>.tgz`. npm [reads a bare `release-assets/<name>.tgz` as a GitHub repository](https://docs.npmjs.com/cli/v11/using-npm/package-spec/); `check-docs` requires the relative file path. A run uses the [workflow file of its own tag](https://docs.github.com/en/actions/concepts/workflows-and-actions/workflows), so the tagged commit must contain the fix.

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
