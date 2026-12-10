# GitHub maintainer setup

This checklist is for the repository owner. The workflows in this repository do not change these GitHub account or repository settings automatically. Some security features depend on repository visibility and the GitHub plan. For the order of the release steps, and what to review before making the repository public, see the [Phase 7 owner checklist](ai/PHASE_7_OWNER_CHECKLIST.md).

## Protect `main`

1. Open the repository on GitHub and click **Settings** → **Rules** → **Rulesets** → **New ruleset** → **New branch ruleset**.
2. Name the ruleset, target the default branch `main`, and set enforcement to **Active**.
3. Require a pull request before merging, block force pushes and branch deletion, and require the CI checks: Node 22, 24, and 26 on Ubuntu, Node 26 on Windows, Python 3.11 to 3.15 on Ubuntu, and Python 3.15 on Windows. Python 3.10 is non-blocking; leave it optional.
4. Require a code-owner review only when an eligible reviewer other than the author is available. The current `CODEOWNERS` owner is `@agustinpobletec`; a one-person repository cannot provide independent review.

Rulesets are available for public repositories on GitHub Free. Private-repository rulesets require GitHub Pro, Team, or Enterprise Cloud. Check [GitHub's current ruleset availability](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets) before relying on enforcement.

## Restrict GitHub Actions

1. Open **Settings** → **Actions** → **General**.
2. Under **Workflow permissions**, choose **Read repository contents and packages permissions**. Leave **Allow GitHub Actions to create and approve pull requests** disabled.
3. Under fork pull request workflows, require approval for first-time or outside contributors before running their workflows.
4. Keep Actions secrets empty unless a future, reviewed workflow strictly needs one. The prepared npm workflow uses OIDC and does not use a long-lived npm token.

The YAML files also set workflow/job permissions explicitly. GitHub recommends limiting `GITHUB_TOKEN` permissions; see [automatic token authentication](https://docs.github.com/en/actions/tutorials/authenticate-with-github_token) and [repository Actions settings](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository).

## Dependency alerts and updates

1. Open **Settings** → **Advanced Security**.
2. Enable the dependency graph, Dependabot alerts, and Dependabot security updates if the controls are available.
3. The committed `dependabot.yml` requests weekly npm updates for `packages/ts`, pip updates for `packages/py` and GitHub Actions updates.

GitHub lists Dependabot alerts and security updates among features available across plans; actual repository settings and supported manifests still determine whether alerts appear. See [Dependabot alerts](https://docs.github.com/en/code-security/concepts/supply-chain-security/dependabot-alerts) and [security updates](https://docs.github.com/en/code-security/concepts/supply-chain-security/dependabot-security-updates).

## CodeQL, dependency review, and Scorecard

- The CodeQL and dependency-review workflows are currently enabled only when the repository is public. Private-repository code scanning and dependency review require GitHub Code Security entitlement; that entitlement has not been confirmed.
- Scorecard publishes results only when the repository is public. A private-repository SARIF path is conditional on Code Security and the `SCORECARD_PRIVATE_GHAS_ENABLED=true` repository variable.
- After making the repository public, confirm successful runs in **Actions** and results in **Security** → **Code scanning**. Do not interpret a workflow file existing as evidence that the feature ran.

See GitHub's [code scanning availability](https://docs.github.com/en/code-security/concepts/code-scanning/code-scanning) and [dependency review availability](https://docs.github.com/code-security/concepts/supply-chain-security/dependency-review).

## Secret scanning and push protection

Open **Settings** → **Advanced Security** and enable secret scanning and push protection if available. GitHub documents these as free by default for public repositories; private-repository availability depends on GitHub Secret Protection and the account/repository plan. Do not put real credentials in fixtures, test keys, or examples. See [secret scanning availability](https://docs.github.com/en/code-security/concepts/secret-security/secret-scanning).

## Private vulnerability reporting

This repository is currently private. GitHub's private vulnerability reporting is documented for public repositories, so the feature is not currently available here. After the repository becomes public:

1. Open **Settings** → **Advanced Security**.
2. Find **Private vulnerability reporting** and click **Enable**.
3. Open **Security** → **Advisories** and confirm the **Report a vulnerability** button is available.

See [GitHub's setup instructions](https://docs.github.com/code-security/how-tos/report-and-fix-vulnerabilities/configure-vulnerability-reporting/configuring-private-vulnerability-reporting-for-a-repository). Until enabled, do not invite external researchers to report through an unconfigured channel.

## Protected npm release environment

This is a manual prerequisite; the workflow cannot protect an environment that has not been configured. Create it before setting any publish variable: GitHub [creates a referenced environment that does not exist](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments) without protection rules. On GitHub Free, Pro and Team, required reviewers are available only for public repositories.

1. Open **Settings** → **Environments** → **New environment** and name it exactly `npm-release`.
2. Add the intended required reviewer(s), and restrict deployments to version tags such as `v*`. If the plan does not offer protection rules for this private repository, keep npm publication disabled until an adequate protected environment is available.
3. npm requires account-level two-factor authentication to manage trusted publishing. Sign in at npmjs.com, click your profile picture → **Account** → **Two-Factor Authentication** → **Enable 2FA**, then save the recovery codes somewhere private and separate from your second-factor device.
4. Before the first release, sign in at npmjs.com and confirm that the account or organization controls the `@agustinpobletec` scope. The read-only `npm view @agustinpobletec/safe-fetch-guard name version --json` returned an ordinary E404 on 2026-12-09. It does not show whether the name is free or whether the account can access the scope. Create or obtain access to the matching npm account/organization and scope manually, then verify registry status. Do not create a placeholder package or use a token-based workaround; explicitly approve and document any bootstrap procedure first.
5. After that prerequisite is resolved and the repository is public, open the package settings on npmjs.com → **Trusted publishing**. Add GitHub Actions with owner `agustinpobletec`, repository `safe-fetch-guard`, workflow filename `release.yml`, and environment `npm-release`. Under **Allowed actions**, also select `npm publish`: configurations created after 2026-09-03 allow only `npm stage publish` otherwise, and the workflow runs `npm publish`.
6. Only when publishing is authorized, set repository variable `NPM_TRUSTED_PUBLISHING_ENABLED` to `true` under **Settings** → **Secrets and variables** → **Actions** → **Variables**. Do not add an npm access token.
7. After trusted publishing is configured, open the npm package **Settings** → **Publishing access** and select **Require two-factor authentication and disallow tokens**. This blocks traditional token publishing while leaving OIDC trusted publishing available.

npm trusted publishing uses short-lived OIDC credentials and requires a GitHub-hosted runner and npm CLI 11.5.1 or later. npm's [trusted publisher guide](https://docs.npmjs.com/trusted-publishers/) explains the one-time setup and [automatic provenance conditions](https://docs.npmjs.com/trusted-publishers/#automatic-provenance-generation); provenance is not generated from a private repository. The first successful publish must happen within two days of creating a trusted publisher configuration. See npm's [2FA setup guide](https://docs.npmjs.com/configuring-two-factor-authentication/) for recovery guidance.

## Protected PyPI release environment

All of these are manual prerequisites for `release-python.yml`.

1. Create the environment `pypi-release` under **Settings** → **Environments**, add required reviewers and restrict deployment to `py-v*` tags. If the plan does not offer protection rules, keep publication disabled.
2. Enable two-factor authentication on the PyPI account.
3. On PyPI, add a [pending trusted publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/) for project `safe-fetch-guard`: owner `agustinpobletec`, repository `safe-fetch-guard`, workflow `release-python.yml`, environment `pypi-release`. A pending publisher allows the first upload and creates the project, so no manual first upload is needed. It does not reserve the name, and name availability has not been verified.
4. Only when publishing is authorized, set the repository variable `PYPI_TRUSTED_PUBLISHING_ENABLED` to `true`.
5. Add a tag ruleset for `py-v*` that restricts updates and deletions, as described below for npm tags.

## Protect release tags

The workflow compares the tag commit across verification and publication, but a tag could still be moved after a workflow check. Add a tag ruleset to prevent that:

1. Open repository **Settings** → **Rulesets** → **New ruleset** → **New tag ruleset**.
2. Name it `Protect version tags` and target `v*.*.*`.
3. Under **Tag protections**, restrict updates and deletions. If restricting creation is available, allow only the trusted maintainer(s).
4. Save the ruleset as **Active** and confirm the owner can still create an authorized version tag.

Ruleset availability and enforcement depend on the repository plan. If this protection cannot be enabled, keep the residual tag-movement risk in mind and do not treat the workflow checks as an immutable-tag guarantee. See [GitHub's tag ruleset instructions](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository).

## Account protection

Enable two-factor authentication on the GitHub account that owns the repository. Open **Settings** under your personal account → **Password and authentication** → **Two-factor authentication** and follow GitHub's current setup flow. Keep recovery codes somewhere private and offline. Organization-wide enforcement is only applicable if the repository is later transferred to an organization.
