# Phase 7 owner checklist

Owner actions only, in order. Status refreshed 2026-12-12; this checklist authorizes nothing. GitHub settings and registry metadata were checked read-only. npm and PyPI account settings still require the owner's sign-in.

The order matters: environments must be protected before any publish variable is set. The acceptance criteria are in [PHASE_7_8_ACCEPTANCE.md](PHASE_7_8_ACCEPTANCE.md); background is in [RELEASING.md](../RELEASING.md) and [MAINTAINER_SETUP.md](../MAINTAINER_SETUP.md).

## 1. Main and the release candidate

- [x] The owner authorized fast-forwarding the 0.1.0 candidate to `main`. After the privacy rewrite, `origin/main` and `origin/phase-6-integrate` both pointed at `62a999b`; its tree matches the approved `00ac7cc` candidate and includes the fixed npm tarball path. The local phase branch now has the later Python candidate.
- [x] Hosted CI passed all 11 jobs on exact commit `62a999b` for both [phase-6-integrate, run #43](https://github.com/agustinpobletec/safe-fetch-guard/actions/runs/48951764261) and [main, run #45](https://github.com/agustinpobletec/safe-fetch-guard/actions/runs/48951764481).
- [x] The owner chose the direct fast-forward deviation. It is no longer a pending decision.
- [x] CI #59 passed all 11 jobs on exact release-record candidate `d089499c62a895be8d42e3c24cd46d1a602d4492` on `phase-6-integrate`. It includes the traceback-redaction fix (`fd485f9`), package documentation (`78231db`) and Phase 7 records. This run predates the follow-up source fixes recorded below and does not verify the current candidate.
- [x] Commit `b6137aa` fixes the frame-retention and TLS assertion findings. The wheel and sdist were rebuilt and installed offline in clean environments; npm packaging was freshly packed and remained byte-identical to the verified archive.
- [x] Evidence commit `02da915` passed all 11 jobs in [CI #60](https://github.com/agustinpobletec/safe-fetch-guard/actions/runs/49014299539), including Python package verification. Its remote branch ref matched that exact SHA.
- [x] Scanned all 11 CI #60 job logs (704,512 characters): no target email/path/credential pattern or non-noreply email matched; GitHub listed zero artifacts.
- [x] Documentation-only descendant `c62ea53` passed all 11 jobs in [CI #61](https://github.com/agustinpobletec/safe-fetch-guard/actions/runs/49015379160); its 11 logs (704,369 characters) had no target pattern match, non-noreply email, or Actions artifact.
- [x] Evidence descendant `f9b1b3f` passed all 11 jobs in [CI #62](https://github.com/agustinpobletec/safe-fetch-guard/actions/runs/49015884812); its 11 logs (704,430 characters) had no target pattern match, non-noreply email, or Actions artifact.
- [ ] Before integration, verify CI and scan logs for the exact branch SHA selected for approval; integrate only that authorized SHA.
- [ ] Before release, verify that the selected `main` commit contains the npm file-path fix. The release workflow uses the file at the tag's commit, so a tag on an older commit could still run the old step.

## 2. Privacy review before changing visibility

Making the repository public exposes its pushed history and branches. GitHub also states that [Actions history and logs become visible to everyone](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/setting-repository-visibility).

- [x] The owner authorized anonymizing commit email/path and retaining the original history privately. `main`, `phase-6-integrate` and fetched pull-request refs now use rewritten history; the private backup was verified and restricted to the owner's account.
- [x] Pattern scan of 20 fetched refs: 152 commits, 727 trees, 587 blobs and 1,466 objects. No match for the targeted personal email, local path or credential patterns. Pull request 1's remaining head ref also had no target email/path match.
- [x] Follow-up scan of CI #43 and #45 logs: 22 jobs and about 1.4 MB scanned, with no targeted email, path or credential matches. GitHub listed zero Actions artifacts.
- [x] Scanned all 22 job logs from CI #57 and #58 (about 1.4 MB): no target email, Windows user path or known credential-token pattern matched. Both runs had zero Actions artifacts.
- [x] Scanned all 11 job logs from CI #59 (about 0.7 MB): no target email, Windows user path or known credential-token pattern matched. The run had zero Actions artifacts. New hosted logs for the updated candidate remain pending.
- [ ] Decide whether the already-scanned history and logs are acceptable for public exposure. The repository remains private until you authorize the visibility change. A scan for specified patterns cannot prove the absence of every secret.
- [x] The only private-key header found is the intentional loopback TLS test key at `packages/ts/test/certs/loopback.key.pem`, documented as test-only. Review it if a complete secret audit requires different treatment.

## 3. Repository visibility and security settings

- [x] GitHub account 2FA is active. Authenticator and GitHub Mobile are configured; GitHub showed recovery codes as viewed.
- [ ] Choose a private Code of Conduct contact to replace the `TODO(owner):` placeholder in [CODE_OF_CONDUCT.md](../../CODE_OF_CONDUCT.md). A public issue is not private.
  - Check afterwards: a test message sent to the contact reaches you.
- [ ] Make the repository public (**Settings** > **General** > **Danger Zone**).
  - Check afterwards: CodeQL, Dependency Review and Scorecard run on their next eligible event. A workflow file is not evidence that it ran.
- [ ] Enable [private vulnerability reporting](https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/configure-vulnerability-reporting/configure-for-a-repository) (**Settings** > **Advanced Security**) after visibility changes, then update [SECURITY.md](../../SECURITY.md) to match the working channel. The read-only endpoint returned 404 while the repo was private; the UI did not show a reporting channel.
  - Check afterwards: **Security** > **Advisories** shows **Report a vulnerability**. Then have [SECURITY.md](../../SECURITY.md) updated, which still says the channel is inactive.
- [ ] Add a [branch ruleset](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository) for `main` and a tag ruleset for `v*.*.*` and `py-v*` that restricts updates and deletions. There are currently zero rulesets. The branch-protection API denied access; read-only browser showed no rules.
  - Check afterwards: both rulesets show **Active**.

## 4. GitHub environments

No GitHub Actions environments exist yet. On GitHub Free, Pro and Team, [required reviewers exist only for public repositories](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments), so do this after section 3 and before section 7. A run that references a missing environment [creates it with no protection rules](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments).

- [ ] Create `npm-release` and `pypi-release` (**Settings** > **Environments**). In each:
  - add yourself as **Required reviewer**;
  - leave **Prevent self-review** off, because with one maintainer nobody else could approve your run;
  - under **Deployment branches and tags**, choose **Selected branches and tags** and add a rule with ref type **Tag**: `v*` for `npm-release`, `py-v*` for `pypi-release`;
  - optionally clear **Allow administrators to bypass configured protection rules**.
  - Check afterwards: each lists the reviewer and one tag rule. The first publish run must stop for review; if it publishes without asking, the protection is wrong.

## 5. npm

- [ ] Sign in to npm, confirm [two-factor authentication](https://docs.npmjs.com/configuring-two-factor-authentication/) and confirm that you control the `@agustinpobletec` [scope](https://docs.npmjs.com/about-scopes/). Local `npm whoami` returned `ENEEDAUTH`; scope control and account settings are unverified.
- [x] Read-only npm metadata lookup for `@agustinpobletec/safe-fetch-guard` returned 404 on 2026-12-12. This confirms no public version was visible then, not scope ownership.
- [ ] In the package owner's terminal, sign in with `npm login --auth-type=web`, confirm `npm whoami` returns the expected account, verify scope ownership, and confirm account 2FA. The local `npm whoami` check returned `ENEEDAUTH`.
- [ ] Authorize the prepared first-publish bootstrap before running it: `dist/npm-bootstrap/agustinpobletec-safe-fetch-guard-0.1.0-bootstrap.0.tgz`, SHA-256 `a312d9b4c21edf00219972c0f6df9432630511cde553e426d659c7eb6bf0ad79`. It contains only a warning README and package manifest, no product code. From the repo root, stage it with:

  ```sh
  npm stage publish ./dist/npm-bootstrap/agustinpobletec-safe-fetch-guard-0.1.0-bootstrap.0.tgz --tag bootstrap --access public
  ```

  npm creates the public `0.0.0-stage` marker while `0.1.0-bootstrap.0` remains private in staging. Do not approve that temporary version. After verifying the marker and recording the stage ID, reject the temporary version with `npm stage reject <stage-id>` and your 2FA to free its version slot. Verify registry state again before proceeding. Staging and the public placeholder require the owner's explicit approval. npm CLI 11.15.0+ and Node 22.14.0+ are required; stage submission itself does not prompt for 2FA, but account 2FA is required and rejecting a stage uses 2FA.
- [ ] After the placeholder exists and the bootstrap stage is rejected, configure the [trusted publisher](https://docs.npmjs.com/trusted-publishers/) in the package settings: GitHub Actions; owner `agustinpobletec`; repository `safe-fetch-guard`; workflow filename `release.yml`; environment `npm-release`; **Allowed actions: select `npm publish`**.
  - New configurations default to `npm stage publish`; this release workflow runs `npm publish`, so direct publish must be explicitly allowed. The protected environment and workflow dispatch confirmation gate the release.
  - It needs a successful publish within 2 days or it expires, so configure it when you are ready to release. It cannot be edited; delete it and create a new one.
  - Check afterwards: compare every field character by character.
- [ ] After the first successful CI publish, set **Publishing access** to **Require two-factor authentication and disallow tokens**, and revoke any token made for the first publication.

## 6. PyPI

- [ ] Sign in to PyPI and confirm account 2FA; this cannot be checked from the current session.
- [x] Read-only PyPI metadata lookup for `safe-fetch-guard` returned 404 on 2026-12-12. This confirms no public project was visible then, not name reservation.
- [ ] From your account sidebar, under **Publishing**, add a [pending publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/): project `safe-fetch-guard`; owner `agustinpobletec`; repository `safe-fetch-guard`; workflow `release-python.yml`; environment `pypi-release`.
  - It allows the first upload and creates the project, so no manual first upload is needed.
  - It does not create or reserve the name until first use, and it is invalidated if someone else registers the project first, so add it shortly before releasing.

## 7. Publication, only when you authorize a release

- [ ] After the owner explicitly authorizes the 0.1.0 release, set the repository variable `NPM_TRUSTED_PUBLISHING_ENABLED=true` and/or `PYPI_TRUSTED_PUBLISHING_ENABLED=true` under **Settings** > **Secrets and variables** > **Actions** > **Variables**. Currently there are no repository/environment variables or secrets. Use repository variables: GitHub documents [environment-level variables](https://docs.github.com/en/actions/reference/workflows-and-actions/variables) as available only after the job starts, and the job condition is evaluated before that. Add no registry token or secret.
- [ ] After separate explicit authorization, push tag `v0.1.0` to the approved `main` release commit, equal to `packages/ts/package.json`. Wait for the tag run to pass. Then **Actions** > **Prepare and publish release** > **Run workflow**, select the tag, enter `PUBLISH v0.1.0` and approve `npm-release`.
  - Check afterwards: the npm page shows [provenance](https://docs.npmjs.com/trusted-publishers/#automatic-provenance-generation) for this repository and workflow, `npm audit signatures` passes in a clean project, and the GitHub release is not a draft and has the tarball, SBOM and `SHA256SUMS.txt`.
- [ ] After separate explicit authorization, push tag `py-v0.1.0`, equal to the version in `packages/py/pyproject.toml`. **Run workflow** on the tag with `PUBLISH py-v0.1.0` and approve `pypi-release`.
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

- [ ] Explicitly accept or reject the remaining low CI-06 test-coverage limitation before release. It is limited to the simulated OS-blocked connect/send cancellation cases; details are in [SECURITY_FINDINGS.md](SECURITY_FINDINGS.md) and [PHASE_6_CLOSURE.md](PHASE_6_CLOSURE.md#ci-06-follow-up-2026-12-12).
- [x] PC-02 has a fix in `fd485f9`; PC-03's caller-frame retention cycle and CI-09's skipped TLS assertions were fixed in `b6137aa`. All three pass the 137-test suite and CI #60; corrected Python artifacts passed clean local installation checks.
- [ ] The optional Python 3.10 CI job passed in runs #43 and #45. The package itself requires Python 3.11 or later; decide whether to keep this non-blocking job for the release workflow.
