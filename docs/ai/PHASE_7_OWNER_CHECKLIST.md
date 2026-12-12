# Phase 7 owner checklist

Owner actions only, in order. Written on 2026-12-10; the linked official pages were read that day. Repository facts refer to `origin/main` at `4327070` and local `phase-6-integrate` as of this commit. This document authorizes nothing. Nothing in it has been tried against GitHub, npm or PyPI.

The order matters: environments must be protected before any publish variable is set. The acceptance criteria are in [PHASE_7_8_ACCEPTANCE.md](PHASE_7_8_ACCEPTANCE.md); background is in [RELEASING.md](../RELEASING.md) and [MAINTAINER_SETUP.md](../MAINTAINER_SETUP.md).

## 1. Bring `main` up to date

- [ ] Authorize pushing the local candidate recorded in [STATE.md](STATE.md#phase-7-local-release-candidate-010-2026-12-11) to `phase-6-integrate`. Check hosted CI against its exact commit, then authorize integration into `main` separately.
  - They include `1751947`. Until it is on `main`, the npm publish step passes a path that npm [reads as a GitHub repository](https://docs.npmjs.com/cli/v11/using-npm/package-spec/) instead of the built tarball. Leave `NPM_TRUSTED_PUBLISHING_ENABLED` unset.
  - A run uses the [workflow file of its own tag](https://docs.github.com/en/actions/concepts/workflows-and-actions/workflows), so a tag on an older commit would still run the old step.
  - Check afterwards: the publish step on `main` reads `archives=(./release-assets/*.tgz)`.
- [ ] Read the [CI run on `main`](https://github.com/agustinpobletec/safe-fetch-guard/actions/runs/48493331998) for `4327070`; no agent session has seen its result.
- [ ] Accept or reject the deviation recorded in [STATE.md](STATE.md#phase-6-closure-and-phase-7-entry-2026-12-10): Phase 6 reached `main` by fast-forward, and the first Phase 7 criterion asks for a merge commit.

## 2. Privacy review before changing visibility

Making the repository public exposes its pushed history and branches. GitHub also states that [Actions history and logs become visible to everyone](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/setting-repository-visibility).

- [ ] Commit identity. Of the 127 commits on `origin/main`, 14 carry a personal email address as both author and committer.
  - Review: `git log origin/main --format='%ae %ce'`.
- [ ] A local Windows user path is in the history: added in `4809595` and removed from the current tree in `46e105d`.
- [ ] A TLS private key for loopback tests is committed on purpose: `packages/ts/test/certs/loopback.key.pem`. It is [test-only material](../../packages/ts/test/certs/README.md), not a credential, and secret scanners may flag it.
- [ ] Scan scope, 2026-12-10: all remote branches and the head of pull request 1. The local path appears only in `4809595` and `46e105d`, the only private key found is the test key, no token pattern matched, and commit messages carry neither an address nor the path. This was a pattern search, not a full secret scan.
- [ ] Past workflow logs and artifacts are acceptable to publish, or you removed them.
- [ ] Decide whether to rewrite history or accept it. This is your decision; no agent rewrites history.
  - Rewriting [changes commit hashes and needs coordination](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository), and old commits can remain reachable in clones and cached views. The commit hashes and CI evidence cited in `docs/` would no longer match.
  - Check afterwards: your decision is recorded in [STATE.md](STATE.md).

## 3. Repository visibility and security settings

- [ ] Turn on [two-factor authentication](https://docs.github.com/en/authentication/securing-your-account-with-two-factor-authentication-2fa/configuring-two-factor-authentication) on your GitHub account and store the recovery codes offline.
- [ ] Choose a private Code of Conduct contact to replace the `TODO(owner):` placeholder in [CODE_OF_CONDUCT.md](../../CODE_OF_CONDUCT.md). A public issue is not private.
  - Check afterwards: a test message sent to the contact reaches you.
- [ ] Make the repository public (**Settings** > **General** > **Danger Zone**).
  - Check afterwards: CodeQL, Dependency Review and Scorecard run on their next eligible event. A workflow file is not evidence that it ran.
- [ ] Enable [private vulnerability reporting](https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/configure-vulnerability-reporting/configure-for-a-repository) (**Settings** > **Advanced Security**).
  - Check afterwards: **Security** > **Advisories** shows **Report a vulnerability**. Then have [SECURITY.md](../../SECURITY.md) updated, which still says the channel is inactive.
- [ ] Add a [branch ruleset](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository) for `main` and a tag ruleset for `v*.*.*` and `py-v*` that restricts updates and deletions. [MAINTAINER_SETUP.md](../MAINTAINER_SETUP.md#protect-main) lists the required checks.
  - Check afterwards: both rulesets show **Active**.

## 4. GitHub environments

On GitHub Free, Pro and Team, [required reviewers exist only for public repositories](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments), so do this after section 3 and before section 7. A run that references a missing environment [creates it with no protection rules](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments).

- [ ] Create `npm-release` and `pypi-release` (**Settings** > **Environments**). In each:
  - add yourself as **Required reviewer**;
  - leave **Prevent self-review** off, because with one maintainer nobody else could approve your run;
  - under **Deployment branches and tags**, choose **Selected branches and tags** and add a rule with ref type **Tag**: `v*` for `npm-release`, `py-v*` for `pypi-release`;
  - optionally clear **Allow administrators to bypass configured protection rules**.
  - Check afterwards: each lists the reviewer and one tag rule. The first publish run must stop for review; if it publishes without asking, the protection is wrong.

## 5. npm

- [ ] Turn on [two-factor authentication](https://docs.npmjs.com/configuring-two-factor-authentication/) on your npm account.
- [ ] Confirm that you control the `@agustinpobletec` [scope](https://docs.npmjs.com/about-scopes/), which matches a user or organization name.
- [ ] Decide how the first publication happens. This blocks the npm release: a trusted publisher needs [a package that already exists](https://docs.npmjs.com/cli/v11/commands/npm-trust/#prerequisites).

  | Option | What happens | Cost |
  | --- | --- | --- |
  | A. Manual publish with 2FA | From your machine, publish the verified tarball of the release commit: `npm publish ./<tarball>.tgz --access public --provenance=false --ignore-scripts`. Keep the `./`. `package.json` requests provenance, which npm [generates only from a supported CI provider](https://docs.npmjs.com/generating-provenance-statements/), hence the flag | That version has no provenance, and its [name and version cannot be used again](https://docs.npmjs.com/cli/v11/commands/npm-publish/), so the workflow release needs a higher version |
  | B. [Staged publish](https://docs.npmjs.com/staged-publishing/) of the new package | `npm stage publish` creates a public placeholder `0.0.0-stage`; the staged content stays private until you approve it with 2FA | A public placeholder, which needs your explicit approval. Requires npm CLI 11.15.0 and Node 22.14.0 or later. Not tried: whether a local `npm stage publish` also needs `--provenance=false`, and configuring the trusted publisher while only the placeholder exists |

  - Check afterwards: the package page exists under your account, and the choice and version are recorded.
- [ ] Configure the [trusted publisher](https://docs.npmjs.com/trusted-publishers/) in the package settings: GitHub Actions; owner `agustinpobletec`; repository `safe-fetch-guard`; workflow filename `release.yml`; environment `npm-release`; **Allowed actions: also select `npm publish`**.
  - Configurations created after 2026-09-03 allow only `npm stage publish` otherwise, and the workflow runs `npm publish`.
  - It needs a successful publish within 2 days or it expires, so configure it when you are ready to release. It cannot be edited; delete it and create a new one.
  - Check afterwards: compare every field character by character.
- [ ] After the first successful CI publish, set **Publishing access** to **Require two-factor authentication and disallow tokens**, and revoke any token made for the first publication.

## 6. PyPI

- [ ] Confirm that your PyPI account has two-factor authentication.
- [ ] Look up `safe-fetch-guard` on PyPI and record the result and date. Its availability has not been verified.
- [ ] From your account sidebar, under **Publishing**, add a [pending publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/): project `safe-fetch-guard`; owner `agustinpobletec`; repository `safe-fetch-guard`; workflow `release-python.yml`; environment `pypi-release`.
  - It allows the first upload and creates the project, so no manual first upload is needed.
  - It does not reserve the name, and it is invalidated if someone else registers the name first, so add it shortly before releasing.

## 7. Publication, only when you authorize a release

- [ ] Under **Settings** > **Secrets and variables** > **Actions** > **Variables**, set the repository variable `NPM_TRUSTED_PUBLISHING_ENABLED` or `PYPI_TRUSTED_PUBLISHING_ENABLED` to `true`. Use repository variables: GitHub documents [environment-level variables](https://docs.github.com/en/actions/reference/workflows-and-actions/variables) as available only after the job starts, and the job condition is evaluated before that. Add no registry token or secret.
- [ ] npm: push tag `vX.Y.Z`, equal to the version in `packages/ts/package.json`, on a `main` commit that contains `1751947`. Wait for the tag run to pass. Then **Actions** > **Prepare and publish release** > **Run workflow**, select the tag, enter `PUBLISH vX.Y.Z` and approve `npm-release`.
  - Check afterwards: the npm page shows [provenance](https://docs.npmjs.com/trusted-publishers/#automatic-provenance-generation) for this repository and workflow, `npm audit signatures` passes in a clean project, and the GitHub release is not a draft and has the tarball, SBOM and `SHA256SUMS.txt`.
- [ ] Python: push tag `py-vX.Y.Z`, equal to the version in `packages/py/pyproject.toml`. **Run workflow** on the tag with `PUBLISH py-vX.Y.Z` and approve `pypi-release`.
  - Check afterwards: PyPI shows the wheel and sdist with [attestations](https://docs.pypi.org/attestations/producing-attestations/), and their hashes equal those in `SHA256SUMS.txt`.
  - Download the `python-release` artifact: it holds the only copy of the SBOM and checksum file and expires after 14 days.
- [ ] After both packages install from the registries, approve or edit the drafts in [docs/community/](../community/).
- [ ] Remove the publish variables if you want publishing off by default.

## If a publish run fails

- Use **Re-run failed jobs**, not all jobs: jobs that are not re-run [keep their outputs](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs). Re-runs are possible for 30 days, but the artifacts last 14.
- npm: look at the package page first. If the version is not there, delete the leftover draft GitHub release and re-run the failed job. If it is there and the release is still a draft, publish the draft by hand and do not re-run.
- PyPI: check what was accepted. Do not rebuild and upload the same version again; if the artifact has expired, release a new version.
- npm and PyPI are independent: one can succeed while the other fails.

## Decisions still open

- [ ] Fix or accept the weak tests (CI-06) and the traceback residual (PC-02) in [SECURITY_FINDINGS.md](SECURITY_FINDINGS.md) before a release.
- [ ] Keep or drop the non-blocking CPython 3.10 job; 3.10 reached end of life on 2026-10-01 according to [STATE.md](STATE.md).
