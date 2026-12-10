# Security Policy

## Supported versions

Only the most recently published package version is supported for security fixes. Older published versions are not supported. The project is currently pre-1.0; if no package version is published, there is no supported released version yet.

The current TypeScript package declares Node.js `^22 || ^24 || ^26` in `packages/ts/package.json`. The Python package declares CPython >=3.11 in `packages/py/pyproject.toml`. These runtime ranges may change between releases.

## Reporting a vulnerability

When available, report vulnerabilities through GitHub Private Vulnerability Reporting: open the repository's **Security** tab, choose **Advisories**, then select **Report a vulnerability**. Do not report security details in a public issue or pull request.

**This channel is not currently active.** The repository is private, and GitHub documents private vulnerability reporting for public repositories. Before inviting external reports, the maintainer must make the repository public and enable the feature in repository settings. No email address or alternate private channel is currently advertised.

Please include the affected version and runtime, the security impact, and the smallest reproducible example. Prefer isolated, offline tests with synthetic addresses and responses. Do not probe or exploit real services, send requests to third-party infrastructure, or include real credentials.

## Response expectations

The maintainer aims to acknowledge a report within 10 business days. Investigation and remediation time depends on severity, reproducibility, and maintainer availability; no fixed remediation deadline is promised. There is no bug bounty program.

## Scope

Reports are in scope when they demonstrate a reproducible security failure in this library's intended SSRF defenses, for example:

- A URL, IP representation, or DNS answer bypasses destination-address policy.
- DNS rebinding or connection behavior causes a request to reach an address other than the validated peer.
- TLS hostname verification, redirect revalidation, or credential stripping fails.
- Response decoding or header processing bypasses documented resource limits.
- An error exposes internal addresses, DNS answers, or other sensitive request details.

Application-specific policy choices, unsupported runtimes, and findings without a demonstrated security impact may be out of scope. A successful report does not imply a guarantee that every deployment or integration is safe.
